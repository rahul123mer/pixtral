#!/usr/bin/env python3
"""
Semantic Search Service for Pixtral Surveillance System
Provides semantic similarity search using stored caption embeddings
"""

import os
import sys
import json
import logging
import requests
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

# Add current directory to path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from postgres_helper import get_surveillance_db
from models import CameraFrameMaster

class SemanticSearchService:
    """
    Semantic Search Service for surveillance footage
    Uses embeddings to find similar captions based on user prompts
    """
    
    def __init__(self, confidence_threshold: float = 0.6):
        """
        Initialize the semantic search service
        
        Args:
            confidence_threshold: Minimum confidence score (0.6 = 60%)
        """
        self.confidence_threshold = confidence_threshold
        self.embedding_model = None
        self.logger = self._setup_logging()
        
        # Initialize embedding model
        self._initialize_embedding_model()
        
        # External API configuration
        self.external_api_url = "http://172.202.182.107/search"
        
        self.logger.info("Semantic Search Service initialized successfully")
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging configuration."""
        logger = logging.getLogger('semantic_search_service')
        logger.setLevel(logging.INFO)
        
        # File handler
        file_handler = logging.FileHandler('semantic_search.log')
        file_handler.setLevel(logging.INFO)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        
        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)
        
        return logger
    
    def _initialize_embedding_model(self):
        """Initialize the sentence transformer model for embeddings."""
        try:
            self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
            self.logger.info("✅ Embedding model initialized successfully")
        except Exception as e:
            self.logger.error(f"Failed to initialize embedding model: {e}")
            raise
    
    def generate_text_embedding(self, text: str) -> np.ndarray:
        """
        Generate embedding for input text
        
        Args:
            text: Input text to embed
            
        Returns:
            Embedding vector as numpy array
        """
        try:
            embedding = self.embedding_model.encode([text])
            return embedding[0]
        except Exception as e:
            self.logger.error(f"Error generating embedding for text: {e}")
            raise
    
    def call_external_api(self, user_prompt: str, session_id: str = "dbweFBARFKVSNDKBAKDNVA") -> Optional[Dict]:
        """
        Call the external search API
        
        Args:
            user_prompt: User's search prompt
            session_id: Session ID for the API call
            
        Returns:
            API response as dictionary or None if failed
        """
        try:
            # Prepare form data for the API call
            form_data = {
                'session_id': session_id,
                'time_range': '',
                'client': '',
                'date_range': '',
                'module': '',
                'text': user_prompt,
                'person_name': '',
                'vertical': ''
            }
            
            self.logger.info(f"Calling external API with prompt: {user_prompt}")
            
            response = requests.post(
                self.external_api_url,
                files=form_data,
                headers={'accept': 'application/json'},
                timeout=30
            )
            
            if response.status_code == 200:
                api_response = response.json()
                self.logger.info("✅ External API call successful")
                return api_response
            else:
                self.logger.error(f"External API call failed: {response.status_code} - {response.text}")
                return None
                
        except requests.exceptions.RequestException as e:
            self.logger.error(f"External API request failed: {e}")
            return None
        except Exception as e:
            self.logger.error(f"Unexpected error in external API call: {e}")
            return None
    
    def get_stored_captions_with_embeddings(self) -> List[Dict]:
        """
        Retrieve all stored captions with their embeddings from database
        
        Returns:
            List of dictionaries with frame info and embeddings
        """
        try:
            db = get_surveillance_db()
            captions_data = []
            
            with db.get_connection() as conn:
                with conn.cursor() as cur:
                    # Query to get all frames with captions and embeddings
                    query = """
                        SELECT 
                            cfm.pkid,
                            cfm.camera_id,
                            cfm.frame_id,
                            cfm.timestamp,
                            cfm.caption,
                            cfm.caption_embedding,
                            cfm.pixtral_analysis,
                            cfm.faces_fk,
                            cfm.weapons_fk,
                            cfm.lpr_fk,
                            cfm.objects_fk
                        FROM camera_frame_master cfm
                        WHERE cfm.caption IS NOT NULL 
                        AND cfm.caption_embedding IS NOT NULL
                        ORDER BY cfm.timestamp DESC
                    """
                    
                    cur.execute(query)
                    results = cur.fetchall()
                    
                    for result in results:
                        pkid, camera_id, frame_id, timestamp, caption, embedding_json, analysis, faces_fk, weapons_fk, lpr_fk, objects_fk = result
                        
                        # Parse embedding from JSON
                        try:
                            embedding = np.array(json.loads(embedding_json)) if embedding_json else None
                        except (json.JSONDecodeError, TypeError):
                            self.logger.warning(f"Failed to parse embedding for frame {frame_id}")
                            embedding = None
                        
                        if embedding is not None:
                            # Handle analysis - it might already be parsed (JSONB) or need parsing (TEXT)
                            parsed_analysis = None
                            if analysis:
                                if isinstance(analysis, dict):
                                    # Already parsed (JSONB type)
                                    parsed_analysis = analysis
                                else:
                                    # String that needs parsing (TEXT type)
                                    try:
                                        parsed_analysis = json.loads(analysis)
                                    except (json.JSONDecodeError, TypeError):
                                        self.logger.warning(f"Failed to parse analysis for frame {frame_id}")
                                        parsed_analysis = None
                            
                            captions_data.append({
                                'pkid': pkid,
                                'camera_id': camera_id,
                                'frame_id': frame_id,
                                'timestamp': timestamp,
                                'caption': caption,
                                'embedding': embedding,
                                'analysis': parsed_analysis,
                                'faces_fk': faces_fk,
                                'weapons_fk': weapons_fk,
                                'lpr_fk': lpr_fk,
                                'objects_fk': objects_fk
                            })
            
            self.logger.info(f"Retrieved {len(captions_data)} stored captions with embeddings")
            return captions_data
            
        except Exception as e:
            self.logger.error(f"Error retrieving stored captions: {e}")
            return []
    
    def get_frame_details_from_child_tables(self, frame_id: str, faces_fk: Optional[int] = None, 
                                          weapons_fk: Optional[int] = None, lpr_fk: Optional[int] = None,
                                          objects_fk: Optional[int] = None) -> Dict[str, Any]:
        """
        Get detailed frame information from child tables using foreign keys
        
        Args:
            frame_id: Frame identifier
            faces_fk: Foreign key to faces table
            weapons_fk: Foreign key to weapons table
            lpr_fk: Foreign key to lpr table
            objects_fk: Foreign key to objects table
            
        Returns:
            Dictionary with frame details including clip_id and paths
        """
        try:
            db = get_surveillance_db()
            frame_details = {
                'frame_id': frame_id,
                'clip_id': None,
                'frame_path': None,
                'clip_path': None,
                'detection_type': None
            }
            
            with db.get_connection() as conn:
                with conn.cursor() as cur:
                    # Check faces table
                    if faces_fk:
                        cur.execute("""
                            SELECT clip_id, frame_path, clip_path, face_id, conf_interval
                            FROM faces WHERE pkid = %s
                        """, (faces_fk,))
                        face_result = cur.fetchone()
                        if face_result:
                            frame_details.update({
                                'clip_id': face_result[0],
                                'frame_path': face_result[1],
                                'clip_path': face_result[2],
                                'detection_type': 'face_recognition',
                                'detection_details': {
                                    'face_id': face_result[3],
                                    'confidence': face_result[4]
                                }
                            })
                    
                    # Check weapons table
                    elif weapons_fk:
                        cur.execute("""
                            SELECT clip_id, frame_path, clip_path, weapon, conf_interval
                            FROM weapons WHERE pkid = %s
                        """, (weapons_fk,))
                        weapon_result = cur.fetchone()
                        if weapon_result:
                            frame_details.update({
                                'clip_id': weapon_result[0],
                                'frame_path': weapon_result[1],
                                'clip_path': weapon_result[2],
                                'detection_type': 'weapon_detection',
                                'detection_details': {
                                    'weapon_type': weapon_result[3],
                                    'confidence': weapon_result[4]
                                }
                            })
                    
                    # Check lpr table
                    elif lpr_fk:
                        cur.execute("""
                            SELECT clip_id, frame_path, clip_path, plate_number, status, conf_interval
                            FROM lpr WHERE pkid = %s
                        """, (lpr_fk,))
                        lpr_result = cur.fetchone()
                        if lpr_result:
                            frame_details.update({
                                'clip_id': lpr_result[0],
                                'frame_path': lpr_result[1],
                                'clip_path': lpr_result[2],
                                'detection_type': 'license_plate_recognition',
                                'detection_details': {
                                    'plate_number': lpr_result[3],
                                    'status': lpr_result[4],
                                    'confidence': lpr_result[5]
                                }
                            })
            
            return frame_details
            
        except Exception as e:
            self.logger.error(f"Error getting frame details for {frame_id}: {e}")
            return {'frame_id': frame_id, 'error': str(e)}
    
    def calculate_similarity(self, prompt_embedding: np.ndarray, stored_embeddings: List[np.ndarray]) -> List[float]:
        """
        Calculate cosine similarity between prompt embedding and stored embeddings
        
        Args:
            prompt_embedding: Embedding of user prompt
            stored_embeddings: List of stored caption embeddings
            
        Returns:
            List of similarity scores (0-1 range)
        """
        try:
            # Reshape prompt embedding for sklearn
            prompt_embedding = prompt_embedding.reshape(1, -1)
            
            # Stack stored embeddings
            stored_matrix = np.vstack(stored_embeddings)
            
            # Calculate cosine similarity
            similarities = cosine_similarity(prompt_embedding, stored_matrix)[0]
            
            return similarities.tolist()
            
        except Exception as e:
            self.logger.error(f"Error calculating similarity: {e}")
            return []
    
    def semantic_search(self, user_prompt: str, top_k: int = 10) -> Dict[str, Any]:
        """
        Perform semantic search on stored captions
        
        Args:
            user_prompt: User's search query
            top_k: Maximum number of results to return
            
        Returns:
            Search results with frame details
        """
        try:
            self.logger.info(f"Starting semantic search for: '{user_prompt}'")
            
            # Step 1: Generate embedding for user prompt
            prompt_embedding = self.generate_text_embedding(user_prompt)
            
            # Step 2: Get all stored captions with embeddings
            stored_captions = self.get_stored_captions_with_embeddings()
            
            if not stored_captions:
                return {
                    'success': False,
                    'message': 'No stored captions found in database',
                    'results': []
                }
            
            # Step 3: Calculate similarities
            stored_embeddings = [item['embedding'] for item in stored_captions]
            similarities = self.calculate_similarity(prompt_embedding, stored_embeddings)
            
            # Step 4: Filter by confidence threshold and sort by similarity
            results = []
            for i, similarity in enumerate(similarities):
                confidence_percentage = similarity * 100
                
                if similarity >= self.confidence_threshold:
                    caption_data = stored_captions[i]
                    
                    # Get detailed frame information from child tables
                    frame_details = self.get_frame_details_from_child_tables(
                        caption_data['frame_id'],
                        caption_data['faces_fk'],
                        caption_data['weapons_fk'],
                        caption_data['lpr_fk'],
                        caption_data['objects_fk']
                    )
                    
                    result = {
                        'frame_id': caption_data['frame_id'],
                        'clip_id': frame_details.get('clip_id'),
                        'frame_path': frame_details.get('frame_path'),
                        'clip_path': frame_details.get('clip_path'),
                        'caption': caption_data['caption'],
                        'confidence_score': similarity,
                        'confidence_percentage': confidence_percentage,
                        'camera_id': caption_data['camera_id'],
                        'timestamp': caption_data['timestamp'].isoformat() if caption_data['timestamp'] else None,
                        'detection_type': frame_details.get('detection_type'),
                        'detection_details': frame_details.get('detection_details'),
                        'pixtral_analysis': caption_data['analysis']
                    }
                    
                    results.append(result)
            
            # Sort by confidence score (highest first)
            results.sort(key=lambda x: x['confidence_score'], reverse=True)
            
            # Limit to top_k results
            results = results[:top_k]
            
            self.logger.info(f"Found {len(results)} results above {self.confidence_threshold*100}% confidence")
            
            return {
                'success': True,
                'query': user_prompt,
                'confidence_threshold': self.confidence_threshold,
                'total_captions_checked': len(stored_captions),
                'results_found': len(results),
                'results': results
            }
            
        except Exception as e:
            self.logger.error(f"Error in semantic search: {e}")
            return {
                'success': False,
                'error': str(e),
                'results': []
            }
    
    def search_with_external_api(self, user_prompt: str, session_id: str = "dbweFBARFKVSNDKBAKDNVA") -> Dict[str, Any]:
        """
        Combined search: external API + local semantic search
        
        Args:
            user_prompt: User's search query
            session_id: Session ID for external API
            
        Returns:
            Combined search results
        """
        try:
            # Call external API
            external_results = self.call_external_api(user_prompt, session_id)
            
            # Perform local semantic search
            local_results = self.semantic_search(user_prompt)
            
            return {
                'success': True,
                'query': user_prompt,
                'session_id': session_id,
                'timestamp': datetime.now().isoformat(),
                'external_api_results': external_results,
                'local_semantic_results': local_results
            }
            
        except Exception as e:
            self.logger.error(f"Error in combined search: {e}")
            return {
                'success': False,
                'error': str(e),
                'query': user_prompt
            }


def main():
    """Main function for testing the semantic search service."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Semantic Search Service for Surveillance')
    parser.add_argument('--query', '-q', required=True, help='Search query')
    parser.add_argument('--confidence', '-c', type=float, default=0.6, help='Confidence threshold (default: 0.6)')
    parser.add_argument('--top-k', '-k', type=int, default=10, help='Maximum results to return (default: 10)')
    parser.add_argument('--external-api', '-e', action='store_true', help='Include external API call')
    parser.add_argument('--session-id', '-s', default='dbweFBARFKVSNDKBAKDNVA', help='Session ID for external API')
    
    args = parser.parse_args()
    
    try:
        # Initialize service
        service = SemanticSearchService(confidence_threshold=args.confidence)
        
        print(f"🔍 Semantic Search Service")
        print(f"Query: '{args.query}'")
        print(f"Confidence Threshold: {args.confidence*100}%")
        print(f"Max Results: {args.top_k}")
        print("=" * 60)
        
        if args.external_api:
            # Combined search
            results = service.search_with_external_api(args.query, args.session_id)
            print("📡 COMBINED SEARCH RESULTS (External API + Local Semantic)")
            print(json.dumps(results, indent=2, default=str))
        else:
            # Local semantic search only
            results = service.semantic_search(args.query, args.top_k)
            
            print("🎯 LOCAL SEMANTIC SEARCH RESULTS")
            print("=" * 40)
            
            if results['success']:
                print(f"✅ Found {results['results_found']} results from {results['total_captions_checked']} captions")
                print()
                
                for i, result in enumerate(results['results'], 1):
                    print(f"Result {i}:")
                    print(f"  📄 Frame ID: {result['frame_id']}")
                    print(f"  🎬 Clip ID: {result['clip_id']}")
                    print(f"  📁 Frame Path: {result['frame_path']}")
                    print(f"  🎥 Clip Path: {result['clip_path']}")
                    print(f"  📝 Caption: {result['caption']}")
                    print(f"  📊 Confidence: {result['confidence_percentage']:.1f}%")
                    print(f"  📹 Camera: {result['camera_id']}")
                    print(f"  🔍 Detection: {result['detection_type']}")
                    print()
            else:
                print(f"❌ Search failed: {results.get('message', results.get('error', 'Unknown error'))}")
    
    except KeyboardInterrupt:
        print("\n🛑 Search interrupted by user")
    except Exception as e:
        print(f"❌ Error: {e}")


if __name__ == "__main__":
    main()
