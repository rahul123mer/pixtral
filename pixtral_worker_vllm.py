#!/usr/bin/env python3
"""
Real Pixtral Worker with VLLM Integration
Integrates user's working Pixtral code with the surveillance system
"""

import os
import sys
import json
import re
import logging
import signal
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta
import yaml

# VLLM and ML dependencies
try:
    from vllm import LLM
    from vllm.sampling_params import SamplingParams
    from sentence_transformers import SentenceTransformer
    import numpy as np
    VLLM_AVAILABLE = True
except ImportError as e:
    print(f"Warning: VLLM dependencies not available: {e}")
    print("Running in mock mode. Install requirements: pip install vllm sentence-transformers")
    VLLM_AVAILABLE = False

# Local imports
from postgres_helper import get_surveillance_db
from models import CameraFrameMaster, Faces, Weapons, LPR
from state_manager import StateManager

class PixtralVLLMWorker:
    """
    Real Pixtral Worker using VLLM for GPU inference
    Processes camera frames with actual Pixtral model
    """
    
    def __init__(self, config_path: str = "config.yaml"):
        """Initialize the Pixtral VLLM worker."""
        self.config = self._load_config(config_path)
        self.logger = self._setup_logging()
        
        # Initialize state manager for tracking processed frames
        pixtral_state_file = self.config.get('pixtral', {}).get('state_file', 'pixtral_state.json')
        self.state_manager = StateManager(pixtral_state_file)
        
        # Initialize VLLM model and embeddings model
        self.llm = None
        self.embedding_model = None
        self.sampling_params = None
        
        if VLLM_AVAILABLE:
            self._initialize_models()
        else:
            self.logger.warning("VLLM not available - running in mock mode")
        
        # Signal handlers for graceful shutdown
        self.should_stop = False
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        self.logger.info("Pixtral VLLM Worker initialized successfully")
    
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """Load configuration from YAML file."""
        try:
            with open(config_path, 'r') as f:
                return yaml.safe_load(f)
        except Exception as e:
            print(f"Error loading config: {e}")
            sys.exit(1)
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging configuration."""
        log_config = self.config.get('logging', {})
        log_level = getattr(logging, log_config.get('level', 'INFO').upper())
        log_file = log_config.get('file', 'pixtral_vllm.log')
        
        logger = logging.getLogger('pixtral_vllm_worker')
        logger.setLevel(log_level)
        
        # File handler
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(log_level)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(log_level)
        
        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)
        
        return logger
    
    def _signal_handler(self, signum: int, frame):
        """Handle shutdown signals gracefully."""
        self.logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.should_stop = True
    
    def _initialize_models(self):
        """Initialize VLLM Pixtral model and embeddings model."""
        try:
            self.logger.info("Initializing Pixtral VLLM model...")
            
            # Initialize Pixtral model with GPU-optimized settings for 46GB VRAM
            pixtral_config = self.config.get('pixtral', {})
            max_model_len = pixtral_config.get('max_model_len', 8192)
            gpu_memory_util = pixtral_config.get('gpu_memory_utilization', 0.80)
            batch_size = pixtral_config.get('batch_size', 15)
            
            self.logger.info(f"Initializing with max_model_len={max_model_len}, gpu_memory_utilization={gpu_memory_util}, batch_size={batch_size}")
            
            self.llm = LLM(
                model=pixtral_config.get('model_name', 'mistralai/Pixtral-12B-2409'),  # User's working model
                tokenizer_mode="mistral",           # Required tokenizer mode
                limit_mm_per_prompt={"image": batch_size},  # Images per batch from config
                max_model_len=max_model_len,        # Context length from config
                max_num_batched_tokens=max_model_len * 2,  # Must be >= max_model_len
                tensor_parallel_size=1,             # Single GPU setup
                gpu_memory_utilization=gpu_memory_util,  # GPU memory % from config
                dtype='half'                        # FP16 for memory efficiency
            )
            
            # Initialize sampling parameters (user's configuration)
            self.sampling_params = SamplingParams(
                max_tokens=1024, 
                temperature=0.0
            )
            
            # Initialize embeddings model for caption embeddings
            self.logger.info("Initializing embeddings model...")
            self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
            
            self.logger.info("✅ VLLM Pixtral and embeddings models initialized successfully")
            
        except Exception as e:
            self.logger.warning(f"Failed to initialize VLLM models: {e}")
            self.logger.info("Falling back to mock mode for development")
            self.llm = None  # Will trigger mock mode
            
            # Still try to initialize embeddings model
            try:
                self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
                self.logger.info("✅ Embeddings model initialized successfully")
            except Exception as embed_error:
                self.logger.warning(f"Embeddings model initialization failed: {embed_error}")
                self.embedding_model = None
    
    def build_scene_analysis_prompt(self, image_paths: List[str]) -> List[Dict[str, Any]]:
        """
        Build Pixtral multimodal prompt for surveillance images.
        Supports both Azure Blob URLs and local file paths.
        """
        system_prompt = (
            "You are a surveillance analysis model (Pixtral). "
            "Analyze all the provided images together as part of one camera feed. "
            "You should identify and summarize the people, their clothing, colors, and visible objects. "
            "Return the result as a single JSON object with these keys:\n\n"
            "caption, scene, attributes, objects, notes, uncertainties.\n\n"
            "Each entry inside attributes must include:\n"
            "gender, mask, hair_color, beard, hat, eyewear, "
            "clothing_wear, top_color, bottom_color, accessories.\n\n"
            "Rules:\n"
            "- Do not include age or height.\n"
            "- Use lowercase values (e.g. 'male', 'no', 'black').\n"
            "- If something is not visible, use 'unknown'.\n"
            "- Ensure valid JSON output only. No explanations."
        )
        
        # Compose multimodal message content
        content = [{"type": "text", "text": "Analyze these surveillance images and describe the scene."}]
        
        # Add images - supports both Azure Blob URLs and local file paths
        for image_path in image_paths:
            # Check if it's already a URL (Azure Blob)
            if image_path.startswith('http://') or image_path.startswith('https://'):
                # Use Azure Blob URL directly
                content.append({"type": "image_url", "image_url": {"url": image_path}})
                self.logger.debug(f"Added Azure Blob URL to prompt: {image_path[:80]}...")
            # Otherwise, it's a local file path
            elif os.path.exists(image_path):
                # Convert local path to file:// URL
                file_url = f"file://{os.path.abspath(image_path)}"
                content.append({"type": "image_url", "image_url": {"url": file_url}})
                self.logger.debug(f"Added local file to prompt: {image_path}")
            else:
                self.logger.warning(f"Image not accessible: {image_path}")
        
        return [
            {"role": "system", "content": [{"type": "text", "text": system_prompt}]},
            {"role": "user", "content": content}
        ]
    
    def get_frame_paths_for_camera(self, camera_id: str, limit: int = 15) -> List[str]:
        """
        Get frame paths for a camera from child tables (faces, weapons, lpr).
        Supports both Azure Blob URLs and local file paths.
        
        Args:
            camera_id: Camera identifier
            limit: Maximum number of frames to fetch
            
        Returns:
            List of frame paths (Azure URLs or local paths)
        """
        frame_paths = []
        
        try:
            db = get_surveillance_db()
            with db.get_connection() as conn:
                with conn.cursor() as cur:
                    # Query to get frame paths from child tables for this camera
                    query = """
                        SELECT DISTINCT 
                            COALESCE(f.frame_path, w.frame_path, l.frame_path) as frame_path,
                            cfm.timestamp
                        FROM camera_frame_master cfm
                        LEFT JOIN faces f ON cfm.faces_fk = f.pkid
                        LEFT JOIN weapons w ON cfm.weapons_fk = w.pkid
                        LEFT JOIN lpr l ON cfm.lpr_fk = l.pkid
                        WHERE cfm.camera_id = %s 
                        AND cfm.caption IS NULL
                        AND (f.frame_path IS NOT NULL OR w.frame_path IS NOT NULL OR l.frame_path IS NOT NULL)
                        ORDER BY cfm.timestamp DESC
                        LIMIT %s
                    """
                    
                    cur.execute(query, (camera_id, limit))
                    results = cur.fetchall()
                    
                    for result in results:
                        frame_path = result[0]
                        if frame_path:
                            # Check if it's an Azure Blob URL
                            if frame_path.startswith('http://') or frame_path.startswith('https://'):
                                frame_paths.append(frame_path)
                                self.logger.debug(f"Using Azure Blob URL: {frame_path[:80]}...")
                            # Check if local file exists
                            elif os.path.exists(frame_path):
                                frame_paths.append(frame_path)
                                self.logger.debug(f"Using local file: {frame_path}")
                            else:
                                self.logger.warning(f"Frame path not accessible (not URL and file doesn't exist): {frame_path}")
            
            self.logger.info(f"Found {len(frame_paths)} valid frame paths for camera {camera_id} (URLs and local files)")
            return frame_paths
            
        except Exception as e:
            self.logger.error(f"Error getting frame paths for camera {camera_id}: {e}")
            return []
    
    def generate_embeddings(self, text: str) -> Optional[List[float]]:
        """Generate embeddings for text using sentence transformers."""
        try:
            if self.embedding_model is None:
                return None
            
            embeddings = self.embedding_model.encode([text])
            return embeddings[0].tolist()
            
        except Exception as e:
            self.logger.error(f"Error generating embeddings: {e}")
            return None
    
    def _generate_rich_embeddings(self, caption: str, pixtral_analysis: Dict) -> Optional[List[float]]:
        """
        Generate rich embeddings from full Pixtral JSON context.
        Combines caption, scene, objects, attributes, and notes for better semantic search.
        """
        try:
            if self.embedding_model is None:
                return None
            
            # Start with caption
            text_parts = [caption]
            
            # Add scene description
            if 'scene' in pixtral_analysis:
                text_parts.append(pixtral_analysis['scene'])
            
            # Add objects
            if 'objects' in pixtral_analysis:
                objects = pixtral_analysis['objects']
                if isinstance(objects, list) and objects:
                    # Convert all objects to strings in case they are dicts
                    object_strs = [str(obj) if not isinstance(obj, str) else obj for obj in objects]
                    text_parts.append(f"Objects: {', '.join(object_strs)}")
            
            # Add person attributes
            if 'attributes' in pixtral_analysis:
                attributes = pixtral_analysis['attributes']
                if isinstance(attributes, list) and len(attributes) > 0:
                    # Get first person's attributes
                    person_attrs = attributes[0]
                    attr_parts = []
                    
                    # Extract key attributes
                    if person_attrs.get('gender') and person_attrs['gender'] != 'unknown':
                        attr_parts.append(person_attrs['gender'])
                    if person_attrs.get('top_color') and person_attrs['top_color'] != 'unknown':
                        attr_parts.append(f"{person_attrs['top_color']} top")
                    if person_attrs.get('bottom_color') and person_attrs['bottom_color'] != 'unknown':
                        attr_parts.append(f"{person_attrs['bottom_color']} bottom")
                    if person_attrs.get('accessories') and person_attrs['accessories'] not in ['unknown', 'none']:
                        attr_parts.append(f"with {person_attrs['accessories']}")
                    if person_attrs.get('clothing_wear') and person_attrs['clothing_wear'] != 'unknown':
                        attr_parts.append(f"{person_attrs['clothing_wear']} wear")
                    if person_attrs.get('beard') == 'yes':
                        attr_parts.append('bearded')
                    if person_attrs.get('mask') == 'yes':
                        attr_parts.append('wearing mask')
                    if person_attrs.get('hat') == 'yes':
                        attr_parts.append('wearing hat')
                    if person_attrs.get('eyewear') == 'yes':
                        attr_parts.append('wearing glasses')
                    
                    if attr_parts:
                        text_parts.append(f"Person: {' '.join(attr_parts)}")
                elif isinstance(attributes, dict):
                    # Handle old format where attributes is a dict
                    attr_parts = []
                    if attributes.get('gender') and attributes['gender'] != 'unknown':
                        attr_parts.append(attributes['gender'])
                    if attributes.get('top_color') and attributes['top_color'] != 'unknown':
                        attr_parts.append(f"{attributes['top_color']} top")
                    if attributes.get('bottom_color') and attributes['bottom_color'] != 'unknown':
                        attr_parts.append(f"{attributes['bottom_color']} bottom")
                    if attr_parts:
                        text_parts.append(f"Person: {' '.join(attr_parts)}")
            
            # Add notes
            if 'notes' in pixtral_analysis:
                notes = pixtral_analysis['notes']
                if notes and notes != 'Mock analysis for development':
                    text_parts.append(notes)
            
            # Combine all parts into rich text for embedding
            combined_text = '. '.join(text_parts)
            
            self.logger.debug(f"Rich embedding text: {combined_text[:150]}...")
            
            # Generate embedding from combined text
            embeddings = self.embedding_model.encode([combined_text])
            return embeddings[0].tolist()
            
        except Exception as e:
            self.logger.error(f"Error generating rich embeddings: {e}")
            # Fallback to caption-only embedding
            return self.generate_embeddings(caption)
    
    def process_camera_frames(self, camera_id: str) -> int:
        """
        Process frames for a specific camera using real Pixtral VLLM.
        
        Args:
            camera_id: Camera identifier
            
        Returns:
            Number of frames processed
        """
        try:
            # Get batch size from config
            batch_size = self.config.get('pixtral', {}).get('batch_size', 3)
            
            # Get frame paths for this camera (use batch_size as limit)
            frame_paths = self.get_frame_paths_for_camera(camera_id, limit=batch_size)
            
            if not frame_paths:
                self.logger.debug(f"No uncaptioned frames found for camera {camera_id}")
                return 0
            
            self.logger.info(f"[PIXTRAL-VLLM] Processing {len(frame_paths)} frames for {camera_id}")
            
            if VLLM_AVAILABLE and self.llm is not None:
                # Real Pixtral processing using user's code
                return self._process_with_real_pixtral(camera_id, frame_paths)
            else:
                # Mock processing for development (VLLM not available or failed to initialize)
                return self._process_with_mock_pixtral(camera_id, frame_paths)
                
        except Exception as e:
            self.logger.error(f"Error processing camera {camera_id}: {e}")
            return 0
    
    def _process_with_real_pixtral(self, camera_id: str, frame_paths: List[str]) -> int:
        """Process frames using real VLLM Pixtral model."""
        try:
            # Build prompt using user's exact method
            messages = self.build_scene_analysis_prompt(frame_paths)
            
            self.logger.info(f"🖼️ Sending {len(frame_paths)} images to Pixtral VLLM model...")
            
            # Perform inference using user's exact method
            start_time = time.time()
            output = self.llm.chat(messages, sampling_params=self.sampling_params)
            inference_time = time.time() - start_time
            
            # Extract and clean model output (user's exact method)
            raw_text = output[0].outputs[0].text.strip()
            clean_text = re.sub(r"```json|```", "", raw_text).strip()
            
            try:
                pixtral_analysis = json.loads(clean_text)
                caption = pixtral_analysis.get('caption', 'Surveillance scene analysis completed')
            except Exception as json_error:
                self.logger.warning(f"JSON parsing failed: {json_error}")
                pixtral_analysis = {"raw_output": clean_text}
                caption = clean_text[:500] if clean_text else "Pixtral analysis completed"
            
            # Generate rich embeddings from full JSON context (Option 3)
            embeddings = self._generate_rich_embeddings(caption, pixtral_analysis)
            
            # Update database with results
            frames_updated = self._update_camera_frames(camera_id, caption, pixtral_analysis, embeddings)
            
            self.logger.info(f"[PIXTRAL-VLLM] {camera_id}: {frames_updated} frames captioned in {inference_time:.2f} seconds")
            
            # Update state tracking
            self._update_pixtral_state(camera_id)
            
            return frames_updated
            
        except Exception as e:
            self.logger.error(f"Real Pixtral processing failed for {camera_id}: {e}")
            return 0
    
    def _process_with_mock_pixtral(self, camera_id: str, frame_paths: List[str]) -> int:
        """Process frames using mock Pixtral for development."""
        try:
            # Mock analysis based on camera and frame content
            mock_analysis = {
                "caption": f"Surveillance scene from {camera_id} showing {len(frame_paths)} frames with detected activities",
                "scene": "surveillance_monitoring",
                "attributes": {
                    "gender": "unknown",
                    "mask": "unknown", 
                    "hair_color": "unknown",
                    "beard": "unknown",
                    "hat": "unknown",
                    "eyewear": "unknown",
                    "clothing_wear": "unknown",
                    "top_color": "unknown",
                    "bottom_color": "unknown",
                    "accessories": "unknown"
                },
                "objects": ["camera_frame"],
                "notes": "Mock analysis for development",
                "uncertainties": ["lighting_conditions"]
            }
            
            caption = mock_analysis["caption"]
            # Generate rich embeddings from full JSON context (Option 3)
            embeddings = self._generate_rich_embeddings(caption, mock_analysis) if self.embedding_model else None
            
            # Update database
            frames_updated = self._update_camera_frames(camera_id, caption, mock_analysis, embeddings)
            
            self.logger.info(f"[PIXTRAL-MOCK] {camera_id}: {frames_updated} frames captioned (mock mode)")
            
            # Update state tracking
            self._update_pixtral_state(camera_id)
            
            return frames_updated
            
        except Exception as e:
            self.logger.error(f"Mock Pixtral processing failed for {camera_id}: {e}")
            return 0
    
    def _update_camera_frames(self, camera_id: str, caption: str, analysis: Dict, embeddings: Optional[List[float]]) -> int:
        """Update camera frames with Pixtral results."""
        try:
            db = get_surveillance_db()
            frames_updated = 0
            
            with db.get_connection() as conn:
                with conn.cursor() as cur:
                    # Update all uncaptioned frames for this camera
                    update_query = """
                        UPDATE camera_frame_master 
                        SET caption = %s, 
                            pixtral_analysis = %s,
                            caption_embedding = %s,
                            updated_at = CURRENT_TIMESTAMP
                        WHERE camera_id = %s 
                        AND caption IS NULL
                    """
                    
                    # Convert embeddings to JSON string format (since using TEXT column)
                    embedding_text = None
                    if embeddings:
                        embedding_text = json.dumps(embeddings)
                    
                    cur.execute(update_query, (
                        caption, 
                        json.dumps(analysis),
                        embedding_text,
                        camera_id
                    ))
                    
                    frames_updated = cur.rowcount
            
            return frames_updated
            
        except Exception as e:
            self.logger.error(f"Error updating frames for {camera_id}: {e}")
            return 0
    
    def _update_pixtral_state(self, camera_id: str):
        """Update Pixtral state tracking."""
        try:
            # Get the latest processed frame PKID for this camera
            db = get_surveillance_db()
            with db.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        SELECT MAX(pkid) FROM camera_frame_master 
                        WHERE camera_id = %s AND caption IS NOT NULL
                    """, (camera_id,))
                    
                    result = cur.fetchone()
                    if result and result[0]:
                        latest_pkid = result[0]
                        self.state_manager.update_state({camera_id: latest_pkid})
                        
        except Exception as e:
            self.logger.error(f"Error updating Pixtral state for {camera_id}: {e}")
    
    def get_active_cameras(self) -> List[str]:
        """Get list of cameras with uncaptioned frames."""
        try:
            db = get_surveillance_db()
            with db.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        SELECT DISTINCT camera_id 
                        FROM camera_frame_master 
                        WHERE caption IS NULL
                        ORDER BY camera_id
                    """)
                    
                    return [row[0] for row in cur.fetchall()]
                    
        except Exception as e:
            self.logger.error(f"Error getting active cameras: {e}")
            return []
    
    def run_single_cycle(self) -> Dict[str, int]:
        """Run a single Pixtral processing cycle."""
        self.logger.info("Running single Pixtral captioning cycle...")
        
        active_cameras = self.get_active_cameras()
        results = {}
        
        if not active_cameras:
            self.logger.info("No cameras with uncaptioned frames found")
            return results
        
        for camera_id in active_cameras:
            if self.should_stop:
                break
            
            frames_processed = self.process_camera_frames(camera_id)
            results[camera_id] = frames_processed
            
            # Small delay between cameras to prevent overload
            if frames_processed > 0:
                time.sleep(1)
        
        total_processed = sum(results.values())
        self.logger.info(f"[PIXTRAL] Captioning cycle completed: {total_processed} frames processed")
        
        return results
    
    def run_continuous(self):
        """Run Pixtral worker in continuous mode."""
        self.logger.info("Starting Pixtral Worker in continuous mode...")
        
        pixtral_config = self.config.get('pixtral', {})
        process_interval = pixtral_config.get('process_interval', 60)  # Process every 60 seconds
        
        while not self.should_stop:
            try:
                cycle_start = time.time()
                
                results = self.run_single_cycle()
                
                cycle_duration = time.time() - cycle_start
                self.logger.debug(f"Cycle completed in {cycle_duration:.2f} seconds")
                
                # Wait for next cycle
                sleep_time = max(0, process_interval - cycle_duration)
                if sleep_time > 0 and not self.should_stop:
                    time.sleep(sleep_time)
                    
            except KeyboardInterrupt:
                self.logger.info("Received keyboard interrupt, shutting down...")
                break
            except Exception as e:
                self.logger.error(f"Error in continuous processing: {e}")
                time.sleep(10)  # Wait before retrying
        
        self.logger.info("Pixtral Worker shutdown complete")

def main():
    """Main entry point for Pixtral VLLM Worker."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Pixtral VLLM Worker for Surveillance System')
    parser.add_argument('--config', default='config.yaml', help='Config file path')
    parser.add_argument('--once', action='store_true', help='Run single cycle and exit')
    parser.add_argument('--continuous', action='store_true', help='Run in continuous mode')
    parser.add_argument('--status', action='store_true', help='Show system status')
    
    args = parser.parse_args()
    
    try:
        worker = PixtralVLLMWorker(args.config)
        
        if args.status:
            active_cameras = worker.get_active_cameras()
            print(f"Active cameras with uncaptioned frames: {len(active_cameras)}")
            for camera in active_cameras:
                print(f"  - {camera}")
            return
        
        if args.once:
            results = worker.run_single_cycle()
            print(f"Captioning results: {results}")
        elif args.continuous:
            worker.run_continuous()
        else:
            # Default to single cycle
            results = worker.run_single_cycle()
            print(f"Captioning results: {results}")
            
    except KeyboardInterrupt:
        print("\nReceived interrupt signal, exiting...")
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
