"""
Pixtral worker for generating captions for surveillance frames.

This worker fetches uncaptioned frames from the database, sends them to
the Pixtral AI model for captioning, and updates the database with
the generated captions.
"""

import os
import sys
import yaml
import time
import logging
import requests
import base64
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from pathlib import Path

# Add the current directory to the Python path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from models import (
    create_database_engine,
    CameraFrameMaster
)
from state_manager import PixtralStateManager


class MockPixtralAPI:
    """
    Mock Pixtral API for testing purposes.
    
    In production, this would be replaced with actual Pixtral API calls.
    """
    
    def __init__(self, context_prompt: str = ""):
        self.context_prompt = context_prompt
        self.call_count = 0
    
    def caption_frames(self, frames: List[Dict[str, Any]]) -> List[Dict[str, str]]:
        """
        Generate mock captions for frames.
        
        Args:
            frames: List of frame data dictionaries
            
        Returns:
            List of caption results
        """
        self.call_count += 1
        results = []
        
        for i, frame in enumerate(frames):
            camera_id = frame['camera_id']
            frame_id = frame['frame_id']
            timestamp = frame['timestamp']
            
            # Generate mock caption based on frame data
            mock_captions = [
                f"Surveillance frame from {camera_id} showing a person walking in the hallway",
                f"Security camera {camera_id} captured an individual near the entrance area",
                f"Frame from {camera_id} shows normal corridor activity with one person visible",
                f"Surveillance footage from {camera_id} displaying routine movement in monitored area",
                f"Security camera {camera_id} recorded a person in the designated surveillance zone"
            ]
            
            caption = mock_captions[i % len(mock_captions)]
            
            results.append({
                'frame_id': frame_id,
                'caption': caption,
                'confidence': 0.85 + (i * 0.02),  # Vary confidence slightly
                'processing_time': 0.5 + (i * 0.1)
            })
        
        # Simulate API delay
        time.sleep(0.2 * len(frames))
        
        return results


class RealPixtralAPI:
    """
    Real Pixtral API client (placeholder implementation).
    
    This would contain the actual integration with Pixtral's API.
    """
    
    def __init__(self, api_key: str, api_url: str, context_prompt: str = ""):
        self.api_key = api_key
        self.api_url = api_url
        self.context_prompt = context_prompt
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/json'
        })
    
    def _encode_image(self, image_path: str) -> str:
        """Encode image to base64."""
        try:
            with open(image_path, 'rb') as image_file:
                return base64.b64encode(image_file.read()).decode('utf-8')
        except Exception as e:
            raise Exception(f"Error encoding image {image_path}: {e}")
    
    def caption_frames(self, frames: List[Dict[str, Any]]) -> List[Dict[str, str]]:
        """
        Send frames to real Pixtral API for captioning.
        
        Args:
            frames: List of frame data dictionaries
            
        Returns:
            List of caption results
        """
        results = []
        
        for frame in frames:
            try:
                # Prepare request payload
                payload = {
                    'model': 'pixtral-12b-2024-10-01',
                    'messages': [
                        {
                            'role': 'user',
                            'content': [
                                {
                                    'type': 'text',
                                    'text': self.context_prompt
                                },
                                {
                                    'type': 'image_url',
                                    'image_url': {
                                        'url': f"data:image/jpeg;base64,{self._encode_image(frame['frame_path'])}"
                                    }
                                }
                            ]
                        }
                    ],
                    'max_tokens': 200
                }
                
                # Make API call
                response = self.session.post(self.api_url, json=payload, timeout=30)
                response.raise_for_status()
                
                # Parse response
                result = response.json()
                caption = result['choices'][0]['message']['content']
                
                results.append({
                    'frame_id': frame['frame_id'],
                    'caption': caption,
                    'confidence': 0.9,  # API doesn't provide confidence
                    'processing_time': 1.0
                })
                
            except Exception as e:
                # Handle individual frame errors
                results.append({
                    'frame_id': frame['frame_id'],
                    'caption': f"Error generating caption: {str(e)}",
                    'confidence': 0.0,
                    'processing_time': 0.0,
                    'error': True
                })
        
        return results


class PixtralWorker:
    """
    Main Pixtral worker that processes uncaptioned frames.
    """
    
    def __init__(self, config_path: str = "config.yaml"):
        """
        Initialize the Pixtral worker.
        
        Args:
            config_path: Path to configuration file
        """
        self.config_path = config_path
        self.config = self._load_config()
        self.running = False
        
        # Setup logging
        self._setup_logging()
        self.logger = logging.getLogger(__name__)
        
        # Initialize database
        self.db = create_database_engine(self.config['database'])
        
        # Initialize state management
        self.state_manager = PixtralStateManager(self.config['pixtral']['state_file'])
        
        # Initialize Pixtral API
        self._initialize_pixtral_api()
        
        self.logger.info("Pixtral Worker initialized successfully")
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from YAML file."""
        try:
            with open(self.config_path, 'r') as file:
                config = yaml.safe_load(file)
            return config
        except Exception as e:
            print(f"Error loading configuration: {e}")
            sys.exit(1)
    
    def _setup_logging(self) -> None:
        """Setup logging configuration."""
        log_config = self.config['logging']
        
        # Use same logging setup as main poller
        logging.basicConfig(
            level=getattr(logging, log_config['level'].upper()),
            format=log_config['format'],
            handlers=[
                logging.FileHandler(log_config['file']),
                logging.StreamHandler(sys.stdout)
            ]
        )
    
    def _initialize_pixtral_api(self) -> None:
        """Initialize Pixtral API client."""
        pixtral_config = self.config['pixtral']
        
        if self.config['development']['mock_pixtral']:
            self.logger.info("Using mock Pixtral API for development")
            self.pixtral_api = MockPixtralAPI(pixtral_config['context_prompt'])
        else:
            self.logger.info("Using real Pixtral API")
            # In production, load API credentials from environment or config
            api_key = os.getenv('PIXTRAL_API_KEY', 'your-api-key-here')
            api_url = os.getenv('PIXTRAL_API_URL', 'https://api.mistral.ai/v1/chat/completions')
            self.pixtral_api = RealPixtralAPI(api_key, api_url, pixtral_config['context_prompt'])
    
    def _get_uncaptioned_frames(self, camera_id: str, limit: int) -> List[Dict[str, Any]]:
        """
        Get uncaptioned frames for a specific camera.
        
        Args:
            camera_id: Camera identifier
            limit: Maximum number of frames to fetch
            
        Returns:
            List of frame data
        """
        # Get last processed frame for this camera
        last_frame_pkid = self.state_manager.get_last_captioned_frame(camera_id) or 0
        
        # Get uncaptioned frames using model method
        frames = CameraFrameMaster.get_uncaptioned_frames(camera_id, limit, last_frame_pkid)
        
        # Enhance frame data with paths from detections
        from models import Faces, Weapons, LPR
        
        for frame in frames:
            frame_path = None
            
            # Try to find a frame path from associated detections
            faces = Faces.get_by_frame_id(frame['frame_id'])
            if faces and faces[0]['frame_path']:
                frame_path = faces[0]['frame_path']
            else:
                weapons = Weapons.get_by_frame_id(frame['frame_id'])
                if weapons and weapons[0]['frame_path']:
                    frame_path = weapons[0]['frame_path']
                else:
                    lprs = LPR.get_by_frame_id(frame['frame_id'])
                    if lprs and lprs[0]['frame_path']:
                        frame_path = lprs[0]['frame_path']
            
            frame['frame_path'] = frame_path
            # Convert timestamp to string if it's a datetime object
            if hasattr(frame['timestamp'], 'isoformat'):
                frame['timestamp'] = frame['timestamp'].isoformat()
        
        return frames
    
    def _update_frame_captions(self, caption_results: List[Dict[str, Any]]) -> int:
        """
        Update frame captions in the database.
        
        Args:
            caption_results: List of caption results from Pixtral API
            
        Returns:
            Number of frames updated
        """
        updated_count = 0
        
        try:
            for result in caption_results:
                if result.get('error'):
                    self.logger.warning(f"Skipping frame {result['frame_id']} due to error: {result['caption']}")
                    continue
                
                # Update the frame caption using model method
                success = CameraFrameMaster.update_caption(result['frame_id'], result['caption'])
                
                if success:
                    updated_count += 1
                else:
                    self.logger.warning(f"Frame not found or update failed: {result['frame_id']}")
            
            return updated_count
            
        except Exception as e:
            self.logger.error(f"Error updating captions: {e}")
            raise
    
    def _process_camera(self, camera_id: str) -> int:
        """
        Process uncaptioned frames for a single camera.
        
        Args:
            camera_id: Camera identifier
            
        Returns:
            Number of frames captioned
        """
        batch_size = self.config['pixtral']['batch_size']
        
        # Get uncaptioned frames
        frames = self._get_uncaptioned_frames(camera_id, batch_size)
        
        if not frames:
            return 0
        
        self.logger.info(f"[PIXTRAL] Processing {len(frames)} frames for {camera_id}")
        
        try:
            # Generate captions
            start_time = time.time()
            caption_results = self.pixtral_api.caption_frames(frames)
            processing_time = time.time() - start_time
            
            # Update database
            updated_count = self._update_frame_captions(caption_results)
            
            # Update state with highest PKID processed
            if frames:
                max_pkid = max(frame['pkid'] for frame in frames)
                self.state_manager.set_last_captioned_frame(camera_id, max_pkid)
            
            self.logger.info(f"[PIXTRAL] {camera_id}: {updated_count} frames captioned "
                           f"in {processing_time:.2f} seconds")
            
            return updated_count
            
        except Exception as e:
            self.logger.error(f"Error processing camera {camera_id}: {e}")
            return 0
    
    def _get_active_cameras(self) -> List[str]:
        """
        Get list of active cameras that have uncaptioned frames.
        
        Returns:
            List of camera IDs
        """
        return CameraFrameMaster.get_active_cameras()
    
    def _single_captioning_cycle(self) -> Dict[str, int]:
        """
        Execute a single captioning cycle across all active cameras.
        
        Returns:
            Dictionary with captioning counts per camera
        """
        if not self.config['pixtral']['enabled']:
            self.logger.debug("Pixtral captioning is disabled")
            return {}
        
        active_cameras = self._get_active_cameras()
        
        if not active_cameras:
            self.logger.debug("No active cameras with uncaptioned frames")
            return {}
        
        results = {}
        total_captioned = 0
        
        for camera_id in active_cameras:
            try:
                count = self._process_camera(camera_id)
                results[camera_id] = count
                total_captioned += count
                
                # Add delay between cameras to avoid overwhelming the API
                if count > 0 and len(active_cameras) > 1:
                    time.sleep(1)
                    
            except Exception as e:
                self.logger.error(f"Error processing camera {camera_id}: {e}")
                results[camera_id] = 0
        
        if total_captioned > 0:
            self.logger.info(f"[PIXTRAL] Captioning cycle completed: {total_captioned} frames processed")
        
        return results
    
    def run_once(self) -> Dict[str, int]:
        """
        Run a single captioning cycle.
        
        Returns:
            Dictionary with results per camera
        """
        self.logger.info("Running single Pixtral captioning cycle...")
        return self._single_captioning_cycle()
    
    def start_continuous(self, interval_minutes: int = 5) -> None:
        """
        Start continuous captioning with specified interval.
        
        Args:
            interval_minutes: Minutes between captioning cycles
        """
        self.logger.info(f"Starting continuous Pixtral captioning (interval: {interval_minutes} minutes)")
        self.running = True
        
        try:
            while self.running:
                cycle_start = time.time()
                
                # Run captioning cycle
                results = self._single_captioning_cycle()
                
                # Calculate sleep time
                cycle_time = time.time() - cycle_start
                sleep_time = max(0, (interval_minutes * 60) - cycle_time)
                
                if sleep_time > 0:
                    self.logger.debug(f"Sleeping for {sleep_time:.1f} seconds until next cycle")
                    time.sleep(sleep_time)
                    
        except KeyboardInterrupt:
            self.logger.info("Received keyboard interrupt")
        finally:
            self.running = False
            self.logger.info("Pixtral Worker stopped")
    
    def get_status(self) -> Dict[str, Any]:
        """Get current status of the Pixtral worker."""
        active_cameras = self._get_active_cameras()
        
        return {
            "running": self.running,
            "active_cameras": active_cameras,
            "last_captioned_frames": self.state_manager.get_captioning_summary(),
            "mock_mode": self.config['development']['mock_pixtral'],
            "batch_size": self.config['pixtral']['batch_size'],
            "enabled": self.config['pixtral']['enabled']
        }


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Pixtral Surveillance Captioning Worker")
    parser.add_argument('--config', default='config.yaml', help='Path to configuration file')
    parser.add_argument('--once', action='store_true', help='Run one captioning cycle and exit')
    parser.add_argument('--continuous', action='store_true', help='Run continuously')
    parser.add_argument('--interval', type=int, default=5, help='Interval in minutes for continuous mode')
    parser.add_argument('--status', action='store_true', help='Show status and exit')
    
    args = parser.parse_args()
    
    try:
        worker = PixtralWorker(args.config)
        
        if args.status:
            status = worker.get_status()
            print("Pixtral Worker Status:")
            for key, value in status.items():
                print(f"  {key}: {value}")
            return
        
        if args.once:
            results = worker.run_once()
            print(f"Captioning results: {results}")
        elif args.continuous:
            worker.start_continuous(args.interval)
        else:
            print("Please specify --once, --continuous, or --status")
            parser.print_help()
        
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
