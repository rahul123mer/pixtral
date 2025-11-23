"""
Main polling service for Pixtral Surveillance System.

Continuously scans configured folders for new JSON files from AI detection
systems (Face Recognition, LPR, Weapon Detection) and ingests them into
the database with proper state management.
"""

import os
import sys
import json
import time
import yaml
import logging
import signal
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path

# Add the current directory to the Python path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from models import (
    create_database_engine,
    CameraFrameMaster,
    Faces,
    Weapons,
    LPR,
    LPRStatus
)
from state_manager import PollingStateManager, create_initial_state_files
from azure_blob_uploader import SurveillanceAzureIntegration


class SurveillancePoller:
    """
    Main surveillance system poller that continuously monitors folders
    for new JSON files and ingests them into the database.
    """
    
    def __init__(self, config_path: str = "config.yaml"):
        """
        Initialize the surveillance poller.
        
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
        self.state_manager = PollingStateManager(self.config['polling']['state_file'])
        
        # Create initial state files if needed
        create_initial_state_files(
            self.config['polling']['state_file'],
            self.config['pixtral']['state_file']
        )
        
        # Initialize Azure integration for file uploads
        self.azure_integration = SurveillanceAzureIntegration()
        
        # Error tracking
        self.consecutive_errors = 0
        self.max_consecutive_errors = self.config['error_handling']['max_consecutive_errors']
        
        self.logger.info("Surveillance Poller initialized successfully")
    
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
        
        # Configure root logger
        logging.basicConfig(
            level=getattr(logging, log_config['level'].upper()),
            format=log_config['format'],
            handlers=[
                logging.FileHandler(log_config['file']),
                logging.StreamHandler(sys.stdout)
            ]
        )
        
        # Set up log rotation (basic implementation)
        logger = logging.getLogger()
        for handler in logger.handlers:
            if isinstance(handler, logging.FileHandler):
                # In production, consider using RotatingFileHandler
                pass
    
    def _scan_folder(self, folder_path: str, detection_type: str) -> List[str]:
        """
        Scan a folder for new JSON files to process.
        
        Args:
            folder_path: Path to scan
            detection_type: Type of detection (fr, lpr, weapon)
            
        Returns:
            List of files to process, sorted by name
        """
        try:
            if not os.path.exists(folder_path):
                self.logger.warning(f"Folder does not exist: {folder_path}")
                return []
            
            # Get all JSON files
            files = []
            # Get all JSON files (including subdirectories)
            files = []
            for root, dirs, file_list in os.walk(folder_path):
                for file in file_list:
                    if any(file.endswith(ext) for ext in self.config['polling']['file_extensions']):
                        # Get relative path from the base folder
                        rel_path = os.path.relpath(os.path.join(root, file), folder_path)
                        files.append(rel_path)            # Sort files (timestamps in filenames make this work correctly)
            files.sort()
            
            # Filter files based on state
            files_to_process = []
            for file in files:
                if self.state_manager.should_process_file(detection_type, file):
                    files_to_process.append(file)
            
            # Limit number of files per scan
            max_files = self.config['polling']['max_files_per_scan']
            if len(files_to_process) > max_files:
                self.logger.warning(f"Found {len(files_to_process)} files, limiting to {max_files}")
                files_to_process = files_to_process[:max_files]
            
            return files_to_process
            
        except Exception as e:
            self.logger.error(f"Error scanning folder {folder_path}: {e}")
            return []
    
    def _parse_json_file(self, file_path: str) -> Optional[Dict[str, Any]]:
        """
        Parse a JSON file and extract relevant data.
        
        Args:
            file_path: Path to JSON file
            
        Returns:
            Parsed JSON data or None if error
        """
        try:
            with open(file_path, 'r') as f:
                data = json.load(f)
            
            # Validate required fields based on config - handle real JSON field names
            camera_id_fields = ['camera_id', 'cam_id', 'Camera_id']
            has_camera_id = any(field in data for field in camera_id_fields)
            
            if self.config['validation']['require_camera_id'] and not has_camera_id:
                self.logger.warning(f"Missing camera_id (checked: {camera_id_fields}) in {file_path}")
                if not self.config['error_handling']['continue_on_json_error']:
                    return None
            
            frame_id_fields = ['frame_id', 'event_id', 'Anomaly_id']
            has_frame_id = any(field in data for field in frame_id_fields)
            
            if self.config['validation']['require_frame_id'] and not has_frame_id:
                self.logger.warning(f"Missing frame_id (checked: {frame_id_fields}) in {file_path}")
                if not self.config['error_handling']['continue_on_json_error']:
                    return None
            
            return data
            
        except json.JSONDecodeError as e:
            self.logger.error(f"Invalid JSON in {file_path}: {e}")
            if not self.config['error_handling']['continue_on_json_error']:
                raise
            return None
        except Exception as e:
            self.logger.error(f"Error reading {file_path}: {e}")
            return None
    
    def _create_master_frame(self, data: Dict[str, Any], detection_type: str) -> Dict[str, Any]:
        """
        Create or get existing master frame record from real production JSON.
        
        Args:
            data: JSON data from production system
            detection_type: Type of detection (fr, lpr, weapon)
            
        Returns:
            Master frame dictionary with pkid
        """
        # Extract camera_id based on detection type and JSON structure
        if detection_type == 'fr':
            camera_id = data.get('camera_id', 'UNKNOWN')
            timestamp_str = data.get('ts_utc')
            frame_id = data.get('event_id', f"fr_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}")
        elif detection_type == 'lpr':
            camera_id = data.get('cam_id', data.get('camera_id', 'UNKNOWN'))  # Handle both field names
            timestamp_str = data.get('ts_utc')
            frame_id = data.get('event_id', f"lpr_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}")
        elif detection_type == 'weapon':
            camera_id = data.get('Camera_id', data.get('camera_id', 'UNKNOWN'))
            timestamp_str = data.get('Timestamp')
            frame_id = data.get('Anomaly_id', f"weapon_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}")
        else:
            # Fallback for unknown types
            camera_id = data.get('camera_id', data.get('cam_id', data.get('Camera_id', 'UNKNOWN')))
            timestamp_str = data.get('timestamp', data.get('ts_utc', data.get('Timestamp')))
            frame_id = data.get('frame_id', data.get('event_id', f"frame_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"))
        
        # Parse timestamp from various formats
        timestamp = datetime.now()  # Default fallback
        if timestamp_str:
            try:
                # Handle ISO format with Z
                if timestamp_str.endswith('Z'):
                    timestamp = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
                # Handle format like "2025/09/22 18:30:38"
                elif '/' in timestamp_str:
                    timestamp = datetime.strptime(timestamp_str, '%Y/%m/%d %H:%M:%S')
                else:
                    timestamp = datetime.fromisoformat(timestamp_str)
            except Exception as e:
                self.logger.warning(f"Could not parse timestamp '{timestamp_str}': {e}")
                timestamp = datetime.now()
        
        # Check if frame already exists
        existing_frame = CameraFrameMaster.get_by_frame_id(frame_id)
        if existing_frame:
            return existing_frame
        
        # Create new frame
        pkid = CameraFrameMaster.create(
            camera_id=camera_id,
            frame_id=frame_id,
            timestamp=timestamp
        )
        
        return {
            'pkid': pkid,
            'camera_id': camera_id,
            'frame_id': frame_id,
            'timestamp': timestamp,
            'caption': None,
            'behavior': None
        }
    
    def _process_fr_data(self, master_frame: Dict[str, Any], data: Dict[str, Any]) -> int:
        """Process Face Recognition data from production JSON."""
        count = 0
        face_pkid = None
        
        # Handle real FR JSON structure with 'subjects' array
        subjects = data.get('subjects', [])
        if subjects:
            # Process first subject in array
            subject = subjects[0]
            
            # Extract paths - prioritize Azure URLs over local paths, handle composite paths
            paths = data.get('paths', {})
            frame_path = (paths.get('frame_url') or 
                         paths.get('frame_path') or 
                         paths.get('composite_frame_path'))
            clip_path = (paths.get('clip_url') or 
                        paths.get('clip_path') or 
                        paths.get('composite_clip_path'))
            
            face_pkid = Faces.create(
                face_id=subject.get('face_id', subject.get('Face_id', 'UNKNOWN')),
                frame_id=master_frame['frame_id'],
                clip_id=subject.get('track_id', str(subject.get('track_id', ''))),  # Use track_id as clip_id
                frame_path=frame_path,  # This will be Azure URL if upload succeeded
                clip_path=clip_path,    # This will be Azure URL if upload succeeded
                conf_interval=subject.get('confidence', 0.0)
            )
            count = 1
        
        # Also handle legacy detections array format for backward compatibility
        detections = data.get('detections', [])
        for detection in detections:
            detection_pkid = Faces.create(
                face_id=detection.get('face_id', 'UNKNOWN'),
                frame_id=master_frame['frame_id'],
                clip_id=detection.get('clip_id'),
                frame_path=detection.get('frame_path'),
                clip_path=detection.get('clip_path'), 
                conf_interval=detection.get('confidence', 0.0)
            )
            # Use the first detection's PKID as the primary face reference
            if face_pkid is None:
                face_pkid = detection_pkid
            count += 1
        
        # Update master frame with face foreign key
        if face_pkid:
            CameraFrameMaster.update_foreign_keys(
                frame_id=master_frame['frame_id'],
                faces_fk=face_pkid
            )
        
        return count
    
    def _process_lpr_data(self, master_frame: Dict[str, Any], data: Dict[str, Any]) -> int:
        """Process License Plate Recognition data from production JSON."""
        count = 0
        lpr_pkid = None
        
        # Handle real LPR JSON structure with 'plate' field
        plate_info = data.get('plate', {})
        if plate_info:
            # Extract paths - prioritize Azure URLs over local paths
            paths = data.get('paths', {})
            frame_path = paths.get('frame_url') or paths.get('frame_path')
            clip_path = paths.get('clip_url') or paths.get('clip_path')
            
            # Determine status
            status = LPRStatus.UNMATCHED
            plate_status = plate_info.get('status', '').lower()
            if plate_status == 'matched':
                status = LPRStatus.MATCHED
            elif plate_status == 'ocr_failed':
                status = LPRStatus.OCR_FAILED
            
            # Process stop words (convert list to string if needed)
            stop_words = plate_info.get('stop_words', [])
            stop_words_str = ', '.join(stop_words) if isinstance(stop_words, list) else str(stop_words or '')
            
            lpr_pkid = LPR.create(
                frame_id=master_frame['frame_id'],
                plate_number=plate_info.get('serial', plate_info.get('plate_number')),
                stopwords=stop_words_str,
                full_text=plate_info.get('raw_text', plate_info.get('full_text')),
                status=status,
                clip_id=None,  # No clip_id in this format
                frame_path=frame_path,  # This will be Azure URL if upload succeeded
                clip_path=clip_path,    # This will be Azure URL if upload succeeded
                conf_interval=plate_info.get('confidence', 0.0)
            )
            count = 1
        
        # Also handle legacy detections array format for backward compatibility
        detections = data.get('detections', [])
        for detection in detections:
            # Determine status
            status = LPRStatus.UNMATCHED
            if detection.get('status') == 'matched':
                status = LPRStatus.MATCHED
            elif detection.get('status') == 'ocr_failed':
                status = LPRStatus.OCR_FAILED
            
            detection_pkid = LPR.create(
                frame_id=master_frame['frame_id'],
                plate_number=detection.get('plate_number'),
                stopwords=detection.get('stopwords'),
                full_text=detection.get('full_text'),
                status=status,
                clip_id=detection.get('clip_id'),
                frame_path=detection.get('frame_path'),
                clip_path=detection.get('clip_path'),
                conf_interval=detection.get('confidence', 0.0)
            )
            # Use the first detection's PKID as the primary LPR reference
            if lpr_pkid is None:
                lpr_pkid = detection_pkid
            count += 1
        
        # Update master frame with LPR foreign key
        if lpr_pkid:
            CameraFrameMaster.update_foreign_keys(
                frame_id=master_frame['frame_id'],
                lpr_fk=lpr_pkid
            )
        
        return count
    
    def _process_weapon_data(self, master_frame: Dict[str, Any], data: Dict[str, Any]) -> int:
        """Process Weapon Detection data from production JSON."""
        count = 0
        weapon_pkid = None
        
        # Handle real weapon JSON structure with 'Object_Details' field
        object_details = data.get('Object_Details', [])
        media_details = data.get('Media_Details', [])
        
        for obj in object_details:
            if obj.get('type') == 'weapon':
                # Extract media paths - prioritize Azure URLs over local paths
                frame_path = None
                clip_path = None
                
                # Check paths object first (Azure URLs will be here)
                paths = data.get('paths', {})
                frame_path = paths.get('frame_url') or paths.get('frame_path')
                clip_path = paths.get('clip_url') or paths.get('clip_path')
                
                # Fallback to Media_Details if paths not available
                if not frame_path and media_details:
                    if isinstance(media_details, list) and media_details:
                        frame_path = media_details[0].get('frame_url') or media_details[0].get('Media_url')
                    elif isinstance(media_details, dict):
                        frame_path = media_details.get('frame_url') or media_details.get('Media_url')
                
                # Extract subject info for clip_id
                subjects = data.get('subjects', [])
                clip_id = None
                if subjects:
                    clip_id = subjects[0].get('Track_id')
                
                current_weapon_pkid = Weapons.create(
                    weapon=obj.get('Name', 'unknown'),
                    frame_id=master_frame['frame_id'],
                    clip_id=clip_id,
                    frame_path=frame_path,  # This will be Azure URL if upload succeeded
                    clip_path=clip_path,    # This will be Azure URL if upload succeeded
                    conf_interval=0.8  # Default confidence since not provided
                )
                # Use the first weapon's PKID as the primary weapon reference
                if weapon_pkid is None:
                    weapon_pkid = current_weapon_pkid
                count += 1
        
        # Also handle legacy detections array format for backward compatibility
        detections = data.get('detections', [])
        for detection in detections:
            detection_pkid = Weapons.create(
                weapon=detection.get('weapon_type', 'unknown'),
                frame_id=master_frame['frame_id'],
                clip_id=detection.get('clip_id'),
                frame_path=detection.get('frame_path'),
                clip_path=detection.get('clip_path'),
                conf_interval=detection.get('confidence', 0.0)
            )
            # Use the first detection's PKID as the primary weapon reference
            if weapon_pkid is None:
                weapon_pkid = detection_pkid
            count += 1
        
        # Update master frame with weapon foreign key
        if weapon_pkid:
            CameraFrameMaster.update_foreign_keys(
                frame_id=master_frame['frame_id'],
                weapons_fk=weapon_pkid
            )
        
        return count
    
    def _prepare_clip_paths(self, data: Dict[str, Any], detection_type: str) -> Dict[str, Any]:
        """
        Prepare clip paths by extracting and resolving them based on detection type.
        
        Args:
            data: JSON data
            detection_type: Type of detection (fr, lpr, weapon)
            
        Returns:
            Updated JSON data with resolved clip paths
        """
        if 'paths' not in data:
            data['paths'] = {}
        
        try:
            if detection_type == 'weapon':
                # Extract mp4 clip from Media_Details array
                media_details = data.get('Media_Details', [])
                for media in media_details:
                    if media.get('Media_type') == 'mp4':
                        clip_path = media.get('Media_url')
                        if clip_path:
                            # Check if absolute path exists, or if it's a relative path
                            if os.path.exists(clip_path):
                                data['paths']['clip_path'] = clip_path
                                self.logger.info(f"[WEAPON] Found clip: {clip_path}")
                            else:
                                # Store it anyway - Azure uploader will handle missing files gracefully
                                data['paths']['clip_path'] = clip_path
                                self.logger.warning(f"[WEAPON] Clip path in JSON but file not found: {clip_path}")
                        break
            
            elif detection_type == 'lpr':
                # Resolve LPR clip path with base directory
                lpr_clip_base = '/home/tj-admin/prod_code/LPR-CTO/clips'
                paths = data.get('paths', {})
                clip_path = paths.get('clip_path')
                
                if clip_path and not os.path.isabs(clip_path):
                    # Relative path - resolve it
                    resolved_clip = os.path.join(lpr_clip_base, clip_path)
                    if os.path.exists(resolved_clip):
                        data['paths']['clip_path'] = resolved_clip
                        self.logger.info(f"[LPR] Resolved clip: {resolved_clip}")
                    else:
                        self.logger.warning(f"[LPR] Clip not found: {resolved_clip}")
            
            elif detection_type == 'fr':
                # Handle composite_clip_path similar to composite_frame_path
                paths = data.get('paths', {})
                composite_clip = paths.get('composite_clip_path')
                
                if composite_clip and not os.path.isabs(composite_clip):
                    # Try resolving with ai-box-prod base
                    fr_base = '/home/tj-admin/ai-box-prod'
                    resolved_clip = os.path.join(fr_base, composite_clip)
                    
                    if os.path.exists(resolved_clip):
                        data['paths']['clip_path'] = resolved_clip
                        self.logger.info(f"[FR] Resolved composite clip: {resolved_clip}")
                    else:
                        self.logger.warning(f"[FR] Composite clip not found: {resolved_clip}")
                elif composite_clip and os.path.exists(composite_clip):
                    # Already absolute path
                    data['paths']['clip_path'] = composite_clip
                    self.logger.info(f"[FR] Using absolute clip path: {composite_clip}")
        
        except Exception as e:
            self.logger.warning(f"[{detection_type.upper()}] Error preparing clip paths: {e}")
        
        return data
    
    def _process_file(self, file_path: str, detection_type: str) -> bool:
        """
        Process a single JSON file with Azure upload integration.
        
        Args:
            file_path: Path to the file
            detection_type: Type of detection (fr, lpr, weapon)
            
        Returns:
            True if processed successfully
        """
        try:
            # Parse JSON
            data = self._parse_json_file(file_path)
            if data is None:
                return False
            
            # Pre-process JSON to extract and resolve clip paths
            data = self._prepare_clip_paths(data, detection_type)
            
            # Upload media files to Azure and update JSON with Azure URLs
            self.logger.info(f"📤 Uploading {detection_type.upper()} media files (frame + clip) to Azure...")
            processed_data = self.azure_integration.process_json_alert_with_azure(data, detection_type)
            
            try:
                # Create or get master frame (now with detection_type parameter)
                master_frame = self._create_master_frame(processed_data, detection_type)
                
                # Process detections based on type (using processed_data with Azure URLs)
                detection_count = 0
                if detection_type == 'fr':
                    detection_count = self._process_fr_data(master_frame, processed_data)
                elif detection_type == 'lpr':
                    detection_count = self._process_lpr_data(master_frame, processed_data)
                elif detection_type == 'weapon':
                    detection_count = self._process_weapon_data(master_frame, processed_data)
                
                filename = os.path.basename(file_path)
                self.logger.info(f"[{detection_type.upper()}] Processed {filename}: "
                               f"{detection_count} detections, frame PKID: {master_frame['pkid']}")
                
                return True
                
            except Exception as e:
                self.logger.error(f"Database error processing {file_path}: {e}")
                if not self.config['error_handling']['continue_on_db_error']:
                    raise
                return False
                
        except Exception as e:
            self.logger.error(f"Error processing {file_path}: {e}")
            return False
    
    def _poll_folder(self, detection_type: str) -> int:
        """
        Poll a single folder for new files.
        
        Args:
            detection_type: Type of detection (fr, lpr, weapon)
            
        Returns:
            Number of files processed
        """
        folder_path = self.config['folders'][detection_type]
        files_to_process = self._scan_folder(folder_path, detection_type)
        
        if not files_to_process:
            return 0
        
        self.logger.info(f"[{detection_type.upper()}] Found {len(files_to_process)} new files to process")
        
        processed_count = 0
        last_processed_file = None
        
        for filename in files_to_process:
            file_path = os.path.join(folder_path, filename)
            
            if self._process_file(file_path, detection_type):
                processed_count += 1
                last_processed_file = filename
            else:
                self.logger.warning(f"[{detection_type.upper()}] Failed to process {filename}")
                # Continue processing other files even if one fails
        
        # Update state with last successfully processed file
        if last_processed_file:
            self.state_manager.set_last_processed_file(detection_type, last_processed_file)
        
        return processed_count
    
    def _single_poll_cycle(self) -> Dict[str, int]:
        """
        Execute a single polling cycle across all folders.
        
        Returns:
            Dictionary with processing counts per detection type
        """
        results = {}
        
        for detection_type in ['fr', 'lpr', 'weapon']:
            try:
                count = self._poll_folder(detection_type)
                results[detection_type] = count
                
                if count > 0:
                    # Reset consecutive error counter on success
                    self.consecutive_errors = 0
                    
            except Exception as e:
                self.logger.error(f"Error polling {detection_type} folder: {e}")
                results[detection_type] = 0
                self.consecutive_errors += 1
        
        return results
    
    def _handle_shutdown(self, signum, frame):
        """Handle shutdown signal."""
        self.logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.running = False
    
    def start(self) -> None:
        """Start the continuous polling loop."""
        self.logger.info("Starting Surveillance Poller...")
        self.logger.info(f"Polling interval: {self.config['polling']['interval_seconds']} seconds")
        self.logger.info(f"Monitoring folders: {list(self.config['folders'].values())}")
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._handle_shutdown)
        signal.signal(signal.SIGTERM, self._handle_shutdown)
        
        self.running = True
        poll_count = 0
        
        try:
            while self.running:
                poll_count += 1
                start_time = time.time()
                
                self.logger.debug(f"Starting poll cycle #{poll_count}")
                
                # Execute polling cycle
                results = self._single_poll_cycle()
                
                # Log results
                total_processed = sum(results.values())
                if total_processed > 0:
                    self.logger.info(f"Poll cycle #{poll_count} completed: "
                                   f"FR={results.get('fr', 0)}, "
                                   f"LPR={results.get('lpr', 0)}, "
                                   f"Weapon={results.get('weapon', 0)} files processed")
                
                # Check error threshold
                if self.consecutive_errors >= self.max_consecutive_errors:
                    self.logger.error(f"Maximum consecutive errors ({self.max_consecutive_errors}) reached")
                    backoff_time = self.config['error_handling']['error_backoff_seconds']
                    self.logger.info(f"Backing off for {backoff_time} seconds...")
                    time.sleep(backoff_time)
                    self.consecutive_errors = 0  # Reset after backoff
                
                # Calculate sleep time
                elapsed_time = time.time() - start_time
                sleep_time = max(0, self.config['polling']['interval_seconds'] - elapsed_time)
                
                if sleep_time > 0:
                    time.sleep(sleep_time)
                    
        except KeyboardInterrupt:
            self.logger.info("Received keyboard interrupt")
        except Exception as e:
            self.logger.error(f"Unexpected error in main loop: {e}")
            raise
        finally:
            self.running = False
            self.logger.info("Surveillance Poller stopped")
    
    def status(self) -> Dict[str, Any]:
        """Get current status of the poller."""
        return {
            "running": self.running,
            "consecutive_errors": self.consecutive_errors,
            "last_processed_files": self.state_manager.get_processing_summary(),
            "config_file": self.config_path,
            "database_type": self.config['database']['type']
        }


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Pixtral Surveillance System Poller")
    parser.add_argument('--config', default='config.yaml', help='Path to configuration file')
    parser.add_argument('--status', action='store_true', help='Show status and exit')
    parser.add_argument('--once', action='store_true', help='Run one polling cycle and exit')
    
    args = parser.parse_args()
    
    try:
        poller = SurveillancePoller(args.config)
        
        if args.status:
            status = poller.status()
            print("Surveillance Poller Status:")
            for key, value in status.items():
                print(f"  {key}: {value}")
            return
        
        if args.once:
            print("Running single polling cycle...")
            results = poller._single_poll_cycle()
            print(f"Results: {results}")
            return
        
        # Start continuous polling
        poller.start()
        
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
