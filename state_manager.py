"""
State management utilities for Pixtral Surveillance System.

Handles tracking of processed files and captioned frames to ensure
idempotent operation and prevent duplicate processing.
"""

import json
import os
import logging
from typing import Dict, Any, Optional
from datetime import datetime


class StateManager:
    """
    Manages state files for tracking processing progress.
    
    Handles both polling state (last processed files) and
    captioning state (last processed frame IDs per camera).
    """
    
    def __init__(self, state_file: str):
        """
        Initialize state manager.
        
        Args:
            state_file: Path to the state file
        """
        self.state_file = state_file
        self.logger = logging.getLogger(__name__)
        self._state = self._load_state()
    
    def _load_state(self) -> Dict[str, Any]:
        """Load state from file or create empty state."""
        if os.path.exists(self.state_file):
            try:
                with open(self.state_file, 'r') as f:
                    state = json.load(f)
                self.logger.info(f"Loaded state from {self.state_file}")
                return state
            except (json.JSONDecodeError, IOError) as e:
                self.logger.warning(f"Error loading state file {self.state_file}: {e}")
                self.logger.info("Starting with empty state")
                return {}
        else:
            self.logger.info(f"State file {self.state_file} not found, starting with empty state")
            return {}
    
    def _save_state(self) -> None:
        """Save current state to file."""
        try:
            # Create directory if it doesn't exist
            os.makedirs(os.path.dirname(self.state_file) if os.path.dirname(self.state_file) else '.', exist_ok=True)
            
            # Write state with timestamp
            state_with_meta = {
                **self._state,
                "_last_updated": datetime.now().isoformat(),
                "_version": "1.0"
            }
            
            with open(self.state_file, 'w') as f:
                json.dump(state_with_meta, f, indent=2)
            
            self.logger.debug(f"State saved to {self.state_file}")
            
        except IOError as e:
            self.logger.error(f"Error saving state to {self.state_file}: {e}")
            raise
    
    def get_state(self, key: str, default: Any = None) -> Any:
        """
        Get a value from state.
        
        Args:
            key: State key
            default: Default value if key not found
            
        Returns:
            State value or default
        """
        return self._state.get(key, default)
    
    def set_state(self, key: str, value: Any) -> None:
        """
        Set a value in state and save to file.
        
        Args:
            key: State key
            value: State value
        """
        self._state[key] = value
        self._save_state()
        self.logger.debug(f"State updated: {key} = {value}")
    
    def update_state(self, updates: Dict[str, Any]) -> None:
        """
        Update multiple state values at once.
        
        Args:
            updates: Dictionary of key-value pairs to update
        """
        self._state.update(updates)
        self._save_state()
        self.logger.debug(f"State updated with {len(updates)} items")
    
    def get_all_state(self) -> Dict[str, Any]:
        """Get all state data."""
        return self._state.copy()
    
    def clear_state(self) -> None:
        """Clear all state data."""
        self._state = {}
        self._save_state()
        self.logger.info("State cleared")


class PollingStateManager(StateManager):
    """
    Specialized state manager for folder polling operations.
    
    Tracks the last processed file for each detection type (FR, LPR, Weapon).
    """
    
    def get_last_processed_file(self, detection_type: str) -> Optional[str]:
        """
        Get the last processed file for a detection type.
        
        Args:
            detection_type: Type of detection (fr, lpr, weapon)
            
        Returns:
            Filename of last processed file or None
        """
        return self.get_state(detection_type)
    
    def set_last_processed_file(self, detection_type: str, filename: str) -> None:
        """
        Set the last processed file for a detection type.
        
        Args:
            detection_type: Type of detection (fr, lpr, weapon)
            filename: Filename that was processed
        """
        self.set_state(detection_type, filename)
        self.logger.info(f"[{detection_type.upper()}] Last processed file: {filename}")
    
    def should_process_file(self, detection_type: str, filename: str) -> bool:
        """
        Check if a file should be processed based on state.
        
        Args:
            detection_type: Type of detection (fr, lpr, weapon)  
            filename: Filename to check
            
        Returns:
            True if file should be processed
        """
        last_processed = self.get_last_processed_file(detection_type)
        
        if last_processed is None:
            return True
        
        # Compare lexicographically (works for timestamp-based filenames)
        return filename > last_processed
    
    def get_processing_summary(self) -> Dict[str, str]:
        """Get summary of last processed files for all detection types."""
        return {
            "fr": self.get_last_processed_file("fr") or "None",
            "lpr": self.get_last_processed_file("lpr") or "None", 
            "weapon": self.get_last_processed_file("weapon") or "None"
        }


class PixtralStateManager(StateManager):
    """
    Specialized state manager for Pixtral captioning operations.
    
    Tracks the last captioned frame PKID for each camera.
    """
    
    def get_last_captioned_frame(self, camera_id: str) -> Optional[int]:
        """
        Get the last captioned frame PKID for a camera.
        
        Args:
            camera_id: Camera identifier
            
        Returns:
            PKID of last captioned frame or None
        """
        return self.get_state(camera_id)
    
    def set_last_captioned_frame(self, camera_id: str, frame_pkid: int) -> None:
        """
        Set the last captioned frame PKID for a camera.
        
        Args:
            camera_id: Camera identifier
            frame_pkid: PKID of the frame that was captioned
        """
        self.set_state(camera_id, frame_pkid)
        self.logger.info(f"[PIXTRAL] {camera_id} last captioned frame: {frame_pkid}")
    
    def get_captioning_summary(self) -> Dict[str, int]:
        """Get summary of last captioned frames for all cameras."""
        return {k: v for k, v in self._state.items() 
                if not k.startswith('_') and isinstance(v, int)}
    
    def update_multiple_cameras(self, camera_updates: Dict[str, int]) -> None:
        """
        Update last captioned frame for multiple cameras.
        
        Args:
            camera_updates: Dictionary mapping camera_id to frame_pkid
        """
        self.update_state(camera_updates)
        for camera_id, frame_pkid in camera_updates.items():
            self.logger.info(f"[PIXTRAL] {camera_id} last captioned frame: {frame_pkid}")


def create_initial_state_files(polling_state_file: str, pixtral_state_file: str) -> None:
    """
    Create initial state files if they don't exist.
    
    Args:
        polling_state_file: Path to polling state file
        pixtral_state_file: Path to Pixtral state file
    """
    # Create initial polling state
    if not os.path.exists(polling_state_file):
        initial_polling_state = {
            "fr": None,
            "lpr": None,
            "weapon": None,
            "_created": datetime.now().isoformat(),
            "_version": "1.0"
        }
        with open(polling_state_file, 'w') as f:
            json.dump(initial_polling_state, f, indent=2)
        print(f"Created initial polling state file: {polling_state_file}")
    
    # Create initial Pixtral state
    if not os.path.exists(pixtral_state_file):
        initial_pixtral_state = {
            "_created": datetime.now().isoformat(),
            "_version": "1.0"
        }
        with open(pixtral_state_file, 'w') as f:
            json.dump(initial_pixtral_state, f, indent=2)
        print(f"Created initial Pixtral state file: {pixtral_state_file}")


if __name__ == "__main__":
    # Demo usage
    import tempfile
    import shutil
    
    # Create temporary directory for demo
    temp_dir = tempfile.mkdtemp()
    try:
        print(f"Demo using temporary directory: {temp_dir}")
        
        # Demo polling state manager
        polling_state_file = os.path.join(temp_dir, "polling_state.json")
        polling_manager = PollingStateManager(polling_state_file)
        
        print("\n--- Polling State Manager Demo ---")
        print("Initial state:", polling_manager.get_processing_summary())
        
        # Simulate processing files
        polling_manager.set_last_processed_file("fr", "2025-10-27T10_30_00Z.json")
        polling_manager.set_last_processed_file("lpr", "2025-10-27T10_25_00Z.json")
        
        print("After processing:", polling_manager.get_processing_summary())
        print(f"Should process new FR file: {polling_manager.should_process_file('fr', '2025-10-27T10_35_00Z.json')}")
        print(f"Should process old FR file: {polling_manager.should_process_file('fr', '2025-10-27T10_20_00Z.json')}")
        
        # Demo Pixtral state manager
        pixtral_state_file = os.path.join(temp_dir, "pixtral_state.json")
        pixtral_manager = PixtralStateManager(pixtral_state_file)
        
        print("\n--- Pixtral State Manager Demo ---")
        print("Initial state:", pixtral_manager.get_captioning_summary())
        
        # Simulate captioning frames
        pixtral_manager.set_last_captioned_frame("CAM01", 125)
        pixtral_manager.set_last_captioned_frame("CAM02", 98)
        
        print("After captioning:", pixtral_manager.get_captioning_summary())
        
    finally:
        # Clean up
        shutil.rmtree(temp_dir)
        print(f"\nDemo completed, cleaned up {temp_dir}")
