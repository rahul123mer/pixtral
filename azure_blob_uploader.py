#!/usr/bin/env python3
"""
Azure Blob Storage uploader for surveillance system.
Uses REAL environment variables from .env file for production uploads.
"""

import os
import logging
from azure.storage.blob import BlobServiceClient, BlobClient, ContainerClient
from typing import Dict, Any, Optional
from pathlib import Path
import hashlib
from datetime import datetime
import sys
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

# Load .env file from project root (dynamically find it)
# Go up two levels from services/pixtral_surveillance to project root
current_dir = Path(__file__).resolve().parent
project_root = current_dir.parent.parent
env_path = project_root / '.env'

if env_path.exists():
    load_dotenv(env_path)
    logger.info(f"✅ Loaded .env from {env_path}")
else:
    logger.warning(f"⚠️ .env file not found at {env_path}, will use existing environment variables")
    load_dotenv()  # Try to load from current directory or environment

class SurveillanceAzureUploader:
    """Azure Blob Storage uploader for surveillance media files."""
    
    def __init__(self):
        # Use the ACTUAL environment variable names from .env file
        self.connection_string = (
            os.getenv("IMAGES_CONNECTION_STRING") or 
            os.getenv("DATA_CONNECTION_STRING") or 
            os.getenv("AZURE_STORAGE_KEY") or
            os.getenv("AZURE_BLOB_CONNECTION_STRING")
        )
        
        self.container_name = os.getenv("AZURE_CONTAINER_NAME", "mediafiles")
        
        # Extract account name from connection string to build correct base URL
        account_name = "ssgcmediastorage"  # default fallback
        if self.connection_string:
            for part in self.connection_string.split(';'):
                if part.startswith('AccountName='):
                    account_name = part.split('=')[1]
                    break
        
        # Use correct base URL from environment or build from account name
        self.base_url = os.getenv("AZURE_BASE_URL", f"https://{account_name}.blob.core.windows.net/{self.container_name}")
        self.is_mock_mode = False

        if not self.connection_string:
            logger.warning("⚠️ No Azure connection string found in any expected environment variables!")
            logger.warning("   Checked: IMAGES_CONNECTION_STRING, DATA_CONNECTION_STRING, AZURE_STORAGE_KEY, AZURE_BLOB_CONNECTION_STRING")
            self.is_mock_mode = True
            return

        try:
            self.blob_service_client = BlobServiceClient.from_connection_string(self.connection_string)
            self.container_client = self.blob_service_client.get_container_client(self.container_name)
            
            # Test the connection and ensure container exists
            try:
                # Try to get container properties (tests connection)
                properties = self.container_client.get_container_properties()
                logger.info(f"✅ Connected to Azure container '{self.container_name}' successfully!")
            except Exception as container_error:
                if "ContainerNotFound" in str(container_error):
                    # Try to create container
                    try:
                        self.container_client.create_container()
                        logger.info(f"✅ Created Azure container '{self.container_name}'")
                    except Exception as create_error:
                        logger.error(f"❌ Could not create container: {create_error}")
                        self.is_mock_mode = True
                        return
                else:
                    logger.error(f"❌ Azure connection test failed: {container_error}")
                    self.is_mock_mode = True
                    return
                    
            logger.info("🔗 Azure Blob Storage uploader initialized successfully!")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Azure Blob Storage: {e}")
            logger.error("   Using mock mode for testing")
            self.is_mock_mode = True

    def _generate_blob_name(self, local_path: str) -> str:
        """Generate a unique blob name based on the local path."""
        try:
            # Get the file name and extension
            path_obj = Path(local_path)
            timestamp = int(datetime.now().timestamp())
            
            # Create a meaningful path structure
            # e.g., "surveillance/fr/camera_id/filename_timestamp.jpg"
            parts = path_obj.parts
            
            if len(parts) >= 3:
                # Extract meaningful parts: detection_type/camera_id/filename
                detection_type = "unknown"
                camera_id = "unknown"
                filename = path_obj.name
                
                # Try to identify detection type from path
                if "lpr" in str(local_path).lower() or "LPR-CTO" in str(local_path) or "LPR_SCHOOL" in str(local_path):
                    detection_type = "lpr"
                elif "fr" in str(local_path).lower() or "/fr/" in str(local_path):
                    detection_type = "fr"
                elif "weapon" in str(local_path).lower() or "prison" in str(local_path).lower():
                    detection_type = "weapon"
                
                # Try to extract camera ID
                for part in parts:
                    if len(part) > 30 and "-" in part:  # Looks like a UUID
                        camera_id = part
                        break
                
                # Generate final blob name
                blob_name = f"surveillance/{detection_type}/{camera_id}/{filename.split('.')[0]}_{timestamp}.{filename.split('.')[-1]}"
                
            else:
                # Fallback for simple paths
                blob_name = f"surveillance/misc/{path_obj.stem}_{timestamp}{path_obj.suffix}"
                
            return blob_name
            
        except Exception as e:
            logger.warning(f"Error generating blob name for {local_path}: {e}")
            # Fallback to simple timestamp-based name
            timestamp = int(datetime.now().timestamp())
            return f"surveillance/upload_{timestamp}_{Path(local_path).name}"

    def upload_file(self, local_file_path: str, blob_name: Optional[str] = None) -> Optional[str]:
        """Upload a local file to Azure Blob Storage and return the public URL."""
        
        if self.is_mock_mode:
            mock_blob_name = blob_name or self._generate_blob_name(local_file_path)
            mock_url = f"{self.base_url}/{mock_blob_name}"
            logger.info(f"🎭 MOCK: Would upload {local_file_path} → {mock_url}")
            return mock_url

        if not os.path.exists(local_file_path):
            logger.warning(f"⚠️ Local file not found for upload: {local_file_path}")
            return None

        if not blob_name:
            blob_name = self._generate_blob_name(local_file_path)

        try:
            blob_client = self.container_client.get_blob_client(blob=blob_name)
            
            # Upload the file
            with open(file=local_file_path, mode="rb") as data:
                blob_client.upload_blob(data, overwrite=True)
                
            # Generate the public URL
            azure_url = f"{self.base_url}/{blob_name}"
            logger.info(f"⬆️ REAL UPLOAD: {local_file_path} → {azure_url}")
            
            return azure_url
            
        except Exception as e:
            logger.error(f"❌ Failed to upload {local_file_path} to Azure: {e}")
            return None

    def upload_surveillance_media(self, frame_path: str, clip_path: str = "", alert_type: str = "") -> Dict[str, Optional[str]]:
        """Upload surveillance media files (frame and optional clip) to Azure."""
        
        # Resolve paths - try multiple locations since JSON comes from ai-box-prod but code runs from ai-box-prod-snl
        if frame_path and not os.path.isabs(frame_path):
            # Try 1: Relative to ai-box-prod (where FR/weapon frames are)
            ai_box_prod = '/home/tj-admin/ai-box-prod'
            path1 = os.path.join(ai_box_prod, frame_path)
            
            # Try 2: For LPR - relative to LPR-CTO frames directory
            lpr_frames_base = '/home/tj-admin/prod_code/LPR-CTO/frames'
            path2 = os.path.join(lpr_frames_base, frame_path)
            
            # Try 3: Relative to current project root
            project_root = os.path.join(os.path.dirname(__file__), '..', '..')
            path3 = os.path.join(project_root, frame_path)
            
            # Use whichever exists (prioritize LPR path for LPR alerts)
            if alert_type == 'lpr' and os.path.exists(path2):
                frame_path = path2
            elif os.path.exists(path1):
                frame_path = path1
            elif os.path.exists(path2):
                frame_path = path2
            elif os.path.exists(path3):
                frame_path = path3
            else:
                # Keep original and let it fail with clear warning
                logger.warning(f"⚠️ Frame file not found in locations: {path1}, {path2}, or {path3}")
        
        if clip_path and not os.path.isabs(clip_path):
            # Same logic for clip paths
            ai_box_prod = '/home/tj-admin/ai-box-prod'
            path1 = os.path.join(ai_box_prod, clip_path)
            
            # For LPR - relative to LPR-CTO clips directory (if they exist)
            lpr_clips_base = '/home/tj-admin/prod_code/LPR-CTO/clips'
            path2 = os.path.join(lpr_clips_base, clip_path)
            
            project_root = os.path.join(os.path.dirname(__file__), '..', '..')
            path3 = os.path.join(project_root, clip_path)
            
            # Use whichever exists (prioritize LPR path for LPR alerts)
            if alert_type == 'lpr' and os.path.exists(path2):
                clip_path = path2
            elif os.path.exists(path1):
                clip_path = path1
            elif os.path.exists(path2):
                clip_path = path2
            elif os.path.exists(path3):
                clip_path = path3
            else:
                logger.warning(f"⚠️ Clip file not found in locations: {path1}, {path2}, or {path3}")
        
        result = {
            'frame_url': None,
            'clip_url': None,
            'success': False
        }
        
        # Upload frame
        if frame_path and os.path.exists(frame_path):
            result['frame_url'] = self.upload_file(frame_path)
            if result['frame_url']:
                logger.info(f"✅ Frame uploaded: {frame_path} → {result['frame_url']}")
            else:
                logger.error(f"❌ Frame upload failed: {frame_path}")
        else:
            logger.warning(f"⚠️ Frame file not found or empty path: {frame_path}")
            
        # Upload clip (if provided)
        if clip_path and os.path.exists(clip_path):
            result['clip_url'] = self.upload_file(clip_path)
            if result['clip_url']:
                logger.info(f"✅ Clip uploaded: {clip_path} → {result['clip_url']}")
            else:
                logger.error(f"❌ Clip upload failed: {clip_path}")
        
        # Determine overall success
        result['success'] = bool(result['frame_url'] or result['clip_url'])
        
        return result

    def download_file(self, azure_url: str, local_file_path: str) -> bool:
        """Download a file from Azure Blob Storage to local filesystem."""
        
        if self.is_mock_mode:
            logger.info(f"🎭 MOCK: Would download {azure_url} → {local_file_path}")
            # Create a mock file for testing
            Path(local_file_path).parent.mkdir(parents=True, exist_ok=True)
            with open(local_file_path, 'w') as f:
                f.write("mock content from azure")
            return True

        try:
            # Extract blob name from URL
            blob_name = azure_url.replace(f"{self.base_url}/", "")
            blob_client = self.container_client.get_blob_client(blob=blob_name)
            
            # Ensure local directory exists
            Path(local_file_path).parent.mkdir(parents=True, exist_ok=True)
            
            # Download the file
            with open(file=local_file_path, mode="wb") as download_file:
                download_file.write(blob_client.download_blob().readall())
                
            logger.info(f"⬇️ Downloaded {azure_url} → {local_file_path}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to download {azure_url}: {e}")
            return False


class SurveillanceAzureIntegration:
    """Integrates Azure upload into surveillance JSON processing workflow."""
    
    def __init__(self):
        self.uploader = SurveillanceAzureUploader()
        self.base_url = self.uploader.base_url
        logger.info("🔗 Surveillance Azure Integration initialized")

    def process_json_alert_with_azure(self, json_data: Dict[str, Any], alert_type: str) -> Dict[str, Any]:
        """
        Process a JSON alert, upload media files to Azure, and update JSON with Azure URLs.
        
        Args:
            json_data: The original JSON alert data
            alert_type: 'fr', 'lpr', or 'weapon'
            
        Returns:
            Updated JSON data with Azure URLs added
        """
        updated_data = json_data.copy()
        
        try:
            frame_path = ""
            clip_path = ""
            
            if alert_type == 'fr':
                # Face Recognition alert
                paths = json_data.get('paths', {})
                frame_path = paths.get("frame_path", "") or paths.get("composite_frame_path", "")
                clip_path = paths.get("clip_path", "") or paths.get("composite_clip_path", "")                
            elif alert_type == 'lpr':
                # License Plate Recognition alert  
                paths = json_data.get('paths', {})
                frame_path = paths.get('frame_path', '')
                clip_path = paths.get('clip_path', '')
                
            elif alert_type == 'weapon':
                # Weapon Detection alert
                media_details = json_data.get('Media_Details', [])
                
                # Handle different Media_Details formats
                if isinstance(media_details, list) and media_details:
                    first_media = media_details[0]
                    frame_path = first_media.get('frame_path', '') or first_media.get('Media_url', '')
                    clip_path = first_media.get('clip_path', '')
                elif isinstance(media_details, dict):
                    frame_path = media_details.get('frame_path', '') or media_details.get('Media_url', '')
                    clip_path = media_details.get('clip_path', '')
                
                # Fallback to paths object
                if not frame_path or not clip_path:
                    paths = json_data.get('paths', {})
                    frame_path = frame_path or paths.get('frame_path', '')
                    clip_path = clip_path or paths.get('clip_path', '')
            
            # Upload media files to Azure
            if frame_path or clip_path:
                upload_result = self.uploader.upload_surveillance_media(frame_path, clip_path, alert_type)
                
                # Update the JSON data with Azure URLs
                if upload_result['frame_url']:
                    # Ensure paths object exists
                    if 'paths' not in updated_data:
                        updated_data['paths'] = {}
                    updated_data['paths']['frame_url'] = upload_result['frame_url']
                    updated_data['paths']['frame_path'] = frame_path  # Keep original for reference
                    
                    # Also update Media_Details for weapon alerts
                    if alert_type == 'weapon':
                        if isinstance(updated_data.get('Media_Details'), list) and updated_data['Media_Details']:
                            updated_data['Media_Details'][0]['frame_url'] = upload_result['frame_url']
                        elif isinstance(updated_data.get('Media_Details'), dict):
                            updated_data['Media_Details']['frame_url'] = upload_result['frame_url']
                
                if upload_result['clip_url']:
                    if 'paths' not in updated_data:
                        updated_data['paths'] = {}
                    updated_data['paths']['clip_url'] = upload_result['clip_url']
                    updated_data['paths']['clip_path'] = clip_path  # Keep original for reference
                    
                    # Also update Media_Details for weapon alerts
                    if alert_type == 'weapon':
                        if isinstance(updated_data.get('Media_Details'), list) and updated_data['Media_Details']:
                            updated_data['Media_Details'][0]['clip_url'] = upload_result['clip_url']
                        elif isinstance(updated_data.get('Media_Details'), dict):
                            updated_data['Media_Details']['clip_url'] = upload_result['clip_url']
                
                logger.info(f"✅ Processed {alert_type} alert with Azure upload - URLs added to JSON")
            else:
                logger.warning(f"⚠️ No media paths found in {alert_type} alert")
                
            return updated_data
            
        except Exception as e:
            logger.error(f"❌ Error processing {alert_type} alert with Azure: {e}")
            return json_data  # Return original data on error


# Test function
def test_azure_connection():
    """Test Azure connection and upload capability."""
    print("🧪 Testing Azure Connection...")
    print("=" * 40)
    
    uploader = SurveillanceAzureUploader()
    
    if uploader.is_mock_mode:
        print("⚠️ Running in MOCK MODE")  
        print("   Real Azure credentials not configured or connection failed")
    else:
        print("✅ REAL AZURE CONNECTION ESTABLISHED!")
        print(f"   Container: {uploader.container_name}")
        print(f"   Base URL: {uploader.base_url}")
        
    return not uploader.is_mock_mode


if __name__ == "__main__":
    # Test the Azure connection when run directly
    test_azure_connection()
