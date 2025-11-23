#!/usr/bin/env python3
"""
Session-Based Search Service for Pixtral Surveillance System
Stores session results and filters progressively on subsequent queries
"""

import os
import sys
import json
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from decimal import Decimal
import uuid

# Add current directory to path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from semantic_search_service import SemanticSearchService
from postgres_helper import get_surveillance_db

class SessionBasedSearchService:
    """
    Session-based search service that:
    1. First query: Searches entire database and stores results for session
    2. Subsequent queries: Filters stored session results based on new prompt
    """
    
    def __init__(self, confidence_threshold: float = 0.5):
        """Initialize the session-based search service."""
        self.confidence_threshold = confidence_threshold
        self.semantic_service = SemanticSearchService(confidence_threshold)
        self.logger = self._setup_logging()
        
        # Initialize session storage in database
        self._init_session_storage()
        
        self.logger.info("Session-Based Search Service initialized successfully")
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging configuration."""
        logger = logging.getLogger('session_search_service')
        logger.setLevel(logging.INFO)
        
        # File handler
        file_handler = logging.FileHandler('session_search.log')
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
    
    def _init_session_storage(self):
        """Initialize session storage tables in database."""
        try:
            db = get_surveillance_db()
            
            with db.get_connection() as conn:
                with conn.cursor() as cur:
                    # Create session storage table
                    cur.execute("""
                        CREATE TABLE IF NOT EXISTS search_sessions (
                            session_id VARCHAR(255) PRIMARY KEY,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            query_count INTEGER DEFAULT 0,
                            last_query TEXT,
                            total_results INTEGER DEFAULT 0,
                            session_data JSONB
                        )
                    """)
                    
                    # Create session results table
                    cur.execute("""
                        CREATE TABLE IF NOT EXISTS session_results (
                            id SERIAL PRIMARY KEY,
                            session_id VARCHAR(255) REFERENCES search_sessions(session_id) ON DELETE CASCADE,
                            frame_id VARCHAR(255),
                            result_data JSONB,
                            relevance_score FLOAT,
                            is_active BOOLEAN DEFAULT true,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            UNIQUE(session_id, frame_id)
                        )
                    """)
                    
                    # Create indexes for performance
                    cur.execute("""
                        CREATE INDEX IF NOT EXISTS idx_session_results_session_id 
                        ON session_results(session_id)
                    """)
                    
                    cur.execute("""
                        CREATE INDEX IF NOT EXISTS idx_session_results_active 
                        ON session_results(session_id, is_active)
                    """)
            
            self.logger.info("Session storage tables initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Error initializing session storage: {e}")
    
    def get_session_info(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get session information from database."""
        try:
            db = get_surveillance_db()
            
            with db.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        SELECT session_id, created_at, updated_at, query_count, 
                               last_query, total_results, session_data
                        FROM search_sessions 
                        WHERE session_id = %s
                    """, (session_id,))
                    
                    result = cur.fetchone()
                    if result:
                        session_id, created_at, updated_at, query_count, last_query, total_results, session_data = result
                        
                        return {
                            'session_id': session_id,
                            'created_at': created_at,
                            'updated_at': updated_at,
                            'query_count': query_count,
                            'last_query': last_query,
                            'total_results': total_results,
                            'session_data': session_data or {}
                        }
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error getting session info: {e}")
            return None
    
    def store_session_results(self, session_id: str, query: str, results: List[Dict[str, Any]]) -> bool:
        """Store search results for a session."""
        try:
            db = get_surveillance_db()
            
            with db.get_connection() as conn:
                with conn.cursor() as cur:
                    # Update or insert session info
                    cur.execute("""
                        INSERT INTO search_sessions (session_id, query_count, last_query, total_results, session_data)
                        VALUES (%s, 1, %s, %s, %s)
                        ON CONFLICT (session_id) 
                        DO UPDATE SET 
                            query_count = search_sessions.query_count + 1,
                            last_query = %s,
                            total_results = %s,
                            updated_at = CURRENT_TIMESTAMP
                    """, (
                        session_id, query, len(results), json.dumps({'last_search_type': 'full_database'}),
                        query, len(results)
                    ))
                    
                    # Clear existing results for this session (if any)
                    cur.execute("""
                        DELETE FROM session_results WHERE session_id = %s
                    """, (session_id,))
                    
                    # Store new results
                    for result in results:
                        # Convert Decimal to float recursively for JSON serialization
                        def clean_decimals(obj):
                            if isinstance(obj, Decimal):
                                return float(obj)
                            elif isinstance(obj, dict):
                                return {k: clean_decimals(v) for k, v in obj.items()}
                            elif isinstance(obj, list):
                                return [clean_decimals(i) for i in obj]
                            else:
                                return obj
                        
                        clean_result = clean_decimals(result)
                        
                        cur.execute("""
                            INSERT INTO session_results (session_id, frame_pkid, caption, similarity_score, result_data)
                            VALUES (%s, %s, %s, %s, %s)
                        """, (
                            session_id,
                            result.get('frame_pkid', result.get('pkid')),
                            result.get('caption', ''),
                            float(result.get('confidence_score', result.get('similarity_score', 0.0))),
                            json.dumps(clean_result)
                        ))
            
            self.logger.info(f"Stored {len(results)} results for session {session_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error storing session results: {e}")
            return False
    
    def get_session_results(self, session_id: str, active_only: bool = True) -> List[Dict[str, Any]]:
        """Get stored results for a session."""
        try:
            db = get_surveillance_db()
            results = []
            
            with db.get_connection() as conn:
                with conn.cursor() as cur:
                    query = """
                        SELECT frame_pkid, result_data, similarity_score, is_active
                        FROM session_results 
                        WHERE session_id = %s
                    """
                    
                    if active_only:
                        query += " AND is_active = true"
                    
                    query += " ORDER BY similarity_score DESC"
                    
                    cur.execute(query, (session_id,))
                    
                    for row in cur.fetchall():
                        frame_pkid, result_data, similarity_score, is_active = row
                        
                        # Parse result data
                        try:
                            result = json.loads(result_data) if isinstance(result_data, str) else result_data
                            results.append(result)
                        except (json.JSONDecodeError, TypeError) as e:
                            self.logger.warning(f"Failed to parse result data for frame {frame_pkid}: {e}")
            
            self.logger.info(f"Retrieved {len(results)} stored results for session {session_id}")
            return results
            
        except Exception as e:
            self.logger.error(f"Error getting session results: {e}")
            return []
    
    def filter_session_results(self, session_id: str, filter_query: str, top_k: int = 50) -> List[Dict[str, Any]]:
        """Filter stored session results based on new query.
        
        Note: filter_query should contain the FULL combined text.
        User is responsible for combining old + new query text.
        """
        try:
            # Get stored results for this session
            stored_results = self.get_session_results(session_id, active_only=True)
            
            if not stored_results:
                self.logger.warning(f"No stored results found for session {session_id}")
                return []
            
            self.logger.info(f"Filtering {len(stored_results)} stored results for session {session_id}")
            self.logger.info(f"Using filter query: '{filter_query}'")
            
            # Use the filter_query directly (user provides full combined text)
            # Generate embedding for the provided query
            filter_embedding = self.semantic_service.generate_text_embedding(filter_query)
            
            # Calculate similarities with stored captions
            filtered_results = []
            
            for result in stored_results:
                caption = result.get('caption', '')
                if caption:
                    # Generate embedding for this caption
                    caption_embedding = self.semantic_service.generate_text_embedding(caption)
                    
                    # Calculate similarity
                    similarity_score = self._calculate_cosine_similarity(filter_embedding, caption_embedding)
                    confidence_percentage = similarity_score * 100
                    
                    # Apply confidence threshold
                    if similarity_score >= self.confidence_threshold:
                        # Update result with new filtering scores
                        filtered_result = result.copy()
                        # Convert numpy float32 to Python float for JSON serialization
                        filtered_result['confidence_score'] = float(similarity_score)
                        filtered_result['confidence_percentage'] = float(confidence_percentage)
                        filtered_result['original_score'] = float(result.get('confidence_score', 0.0))
                        filtered_result['filter_query'] = filter_query  # User-provided full query
                        
                        filtered_results.append(filtered_result)
            
            # Sort by new confidence score
            filtered_results.sort(key=lambda x: x['confidence_score'], reverse=True)
            
            # Limit results
            filtered_results = filtered_results[:top_k]
            
            self.logger.info(f"Filtered to {len(filtered_results)} results above {self.confidence_threshold*100}% confidence")
            
            # Update session info with user-provided query
            self._update_session_filter_info(session_id, filter_query, len(filtered_results))
            
            return filtered_results
            
        except Exception as e:
            self.logger.error(f"Error filtering session results: {e}")
            return []
    
    def _calculate_cosine_similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """Calculate cosine similarity between two embeddings."""
        try:
            import numpy as np
            
            # Convert to numpy arrays
            vec1 = np.array(embedding1)
            vec2 = np.array(embedding2)
            
            # Calculate cosine similarity
            dot_product = np.dot(vec1, vec2)
            magnitude1 = np.linalg.norm(vec1)
            magnitude2 = np.linalg.norm(vec2)
            
            if magnitude1 == 0 or magnitude2 == 0:
                return 0.0
            
            similarity = dot_product / (magnitude1 * magnitude2)
            return max(0.0, min(1.0, similarity))  # Clamp between 0 and 1
            
        except Exception as e:
            self.logger.error(f"Error calculating similarity: {e}")
            return 0.0
    
    def _update_session_filter_info(self, session_id: str, filter_query: str, result_count: int):
        """Update session info after filtering."""
        try:
            db = get_surveillance_db()
            
            with db.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        UPDATE search_sessions 
                        SET query_count = query_count + 1,
                            last_query = %s,
                            total_results = %s,
                            updated_at = CURRENT_TIMESTAMP,
                            session_data = COALESCE(session_data, '{}'::jsonb) || %s::jsonb
                        WHERE session_id = %s
                    """, (
                        filter_query,
                        result_count,
                        json.dumps({
                            'last_search_type': 'session_filter',
                            'filter_query': filter_query,
                            'filtered_results': result_count
                        }),
                        session_id
                    ))
            
        except Exception as e:
            self.logger.error(f"Error updating session filter info: {e}")
    
    def session_search(self, text_query: str, session_id: str, top_k: int = 50) -> Dict[str, Any]:
        """
        Perform session-based search:
        - First query: Search entire database and store results
        - Subsequent queries: Client sends ALREADY COMBINED text, filter from STORED results
        """
        try:
            self.logger.info(f"Session search request: query='{text_query}', session='{session_id}'")
            
            # Check if session exists
            session_info = self.get_session_info(session_id)
            
            # Track what query is actually used for searching
            actual_query_used = text_query
            
            if session_info is None:
                # First query for this session - search entire database
                self.logger.info(f"First query for session {session_id} - searching entire database")
                
                # Perform full semantic search
                search_results = self.semantic_service.semantic_search(text_query, top_k)
                
                if not search_results.get('success', False):
                    return self._create_error_response(
                        "Initial search failed", 
                        text_query, 
                        session_id
                    )
                
                results_list = search_results.get('results', [])
                
                # Store results for this session
                if results_list:
                    self.store_session_results(session_id, text_query, results_list)
                
                search_type = "initial_database_search"
                
            else:
                # Subsequent query - filter stored results
                # CLIENT sends ALREADY COMBINED text (e.g., "person parking with backpack")
                self.logger.info(f"Subsequent query for session {session_id} - filtering STORED results")
                self.logger.info(f"Previous queries: {session_info['query_count']}, Last: '{session_info['last_query']}'")
                self.logger.info(f"Client-provided combined query: '{text_query}'")
                
                # Use client-provided query as-is (client already combined it)
                actual_query_used = text_query
                
                # Filter from STORED session results (NOT database search!)
                results_list = self.filter_session_results(session_id, text_query, top_k)
                search_type = "session_result_filtering"
            
            # Format results in external API format
            formatted_results = []
            for result in results_list:
                formatted_result = {
                    "clip_path": result.get('clip_path', ''),
                    "frame_url": result.get('frame_path', ''),
                    "caption": result.get('caption', ''),
                    "score": result.get('confidence_score', 0.0),
                    "match_percentage": result.get('confidence_percentage', 0.0),
                    # Also include original field names for compatibility
                    "confidence_score": result.get('confidence_score', 0.0),
                    "confidence_percentage": result.get('confidence_percentage', 0.0),
                    "filter_query": result.get('filter_query', ''),
                    # Additional metadata
                    "frame_id": result.get('frame_id', ''),
                    "frame_pkid": result.get('frame_pkid', result.get('pkid', '')),
                    "camera_id": result.get('camera_id', ''),
                    "detection_type": result.get('detection_type', '')
                }
                
                # Add original score for filtered results
                if 'original_score' in result:
                    formatted_result['original_match_percentage'] = result['original_score'] * 100
                    formatted_result['original_score'] = result['original_score']
                
                formatted_results.append(formatted_result)
            
            # Get updated session info
            updated_session_info = self.get_session_info(session_id)
            
            # Create API response
            api_response = {
                "session_id": session_id,
                "inputs": {
                    "text": text_query,
                    "image": None,
                    "audio": None,
                    "audio_transcription": None,
                    "image_path": None
                },
                "variables": {
                    "location": "",
                    "date": None,
                    "time": None,
                    "appearance": "",
                    "activity": "",
                    "output_type": ""
                },
                "query_text": text_query,
                "combined_by_client": text_query,
                "first_query": session_info['last_query'] if session_info else text_query,
                "current_query": text_query,
                "followup_prompt": self._generate_session_followup_prompt(search_type, updated_session_info),
                "session_metadata": {
                    "search_type": search_type,
                    "query_count": updated_session_info['query_count'] if updated_session_info else 1,
                    "total_results": len(formatted_results),
                    "client_combined": True if session_info else False,
                    "session_created": updated_session_info['created_at'].isoformat() if updated_session_info and updated_session_info['created_at'] else datetime.now().isoformat()
                },
                "video_search_response": {
                    "results": formatted_results
                }
            }
            
            self.logger.info(f"Session search completed: {len(formatted_results)} results using {search_type}")
            
            return api_response
            
        except Exception as e:
            self.logger.error(f"Error in session search: {e}")
            return self._create_error_response(str(e), text_query, session_id)
    
    def _generate_session_followup_prompt(self, search_type: str, session_info: Optional[Dict[str, Any]]) -> str:
        """Generate appropriate followup prompt based on search type."""
        if search_type == "initial_database_search":
            return ("Initial search completed. You can now refine these results by providing more specific details " +
                   "in your next query with the same session ID.")
        else:
            query_count = session_info['query_count'] if session_info else 1
            return (f"Filtered results from previous search (Query {query_count} for this session). " +
                   "Continue with same session ID to further refine, or use new session ID to start fresh search.")
    
    def _create_error_response(self, error_msg: str, text_query: str, session_id: str) -> Dict[str, Any]:
        """Create error response in API format."""
        return {
            "session_id": session_id,
            "inputs": {"text": text_query, "image": None, "audio": None, "audio_transcription": None, "image_path": None},
            "variables": {"location": "", "date": None, "time": None, "appearance": "", "activity": "", "output_type": ""},
            "error": error_msg,
            "video_search_response": {"results": []}
        }
    
    def clear_session(self, session_id: str) -> bool:
        """Clear all data for a session."""
        try:
            db = get_surveillance_db()
            
            with db.get_connection() as conn:
                with conn.cursor() as cur:
                    # Delete session results first (due to foreign key)
                    cur.execute("DELETE FROM session_results WHERE session_id = %s", (session_id,))
                    
                    # Delete session info
                    cur.execute("DELETE FROM search_sessions WHERE session_id = %s", (session_id,))
            
            self.logger.info(f"Cleared session {session_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error clearing session {session_id}: {e}")
            return False
    
    def cleanup_old_sessions(self, hours_old: int = 24) -> int:
        """Clean up sessions older than specified hours."""
        try:
            db = get_surveillance_db()
            
            with db.get_connection() as conn:
                with conn.cursor() as cur:
                    # Delete old sessions
                    cur.execute("""
                        DELETE FROM search_sessions 
                        WHERE created_at < CURRENT_TIMESTAMP - INTERVAL '%s hours'
                    """, (hours_old,))
                    
                    deleted_count = cur.rowcount
            
            self.logger.info(f"Cleaned up {deleted_count} sessions older than {hours_old} hours")
            return deleted_count
            
        except Exception as e:
            self.logger.error(f"Error cleaning up old sessions: {e}")
            return 0


def main():
    """Test the session-based search service."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Test Session-Based Search Service')
    parser.add_argument('--session-id', '-s', default='test_session_123', help='Session ID')
    parser.add_argument('--query', '-q', required=True, help='Search query')
    parser.add_argument('--clear', action='store_true', help='Clear session before search')
    
    args = parser.parse_args()
    
    # Initialize service
    service = SessionBasedSearchService(confidence_threshold=0.3)
    
    # Clear session if requested
    if args.clear:
        service.clear_session(args.session_id)
        print(f"✅ Cleared session {args.session_id}")
    
    # Perform search
    results = service.session_search(args.query, args.session_id)
    
    # Display results
    print("🔍 SESSION-BASED SEARCH RESULTS")
    print("=" * 50)
    print(json.dumps(results, indent=2, default=str))

if __name__ == "__main__":
    main()
