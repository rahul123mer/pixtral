"""
PostgreSQL models for Pixtral Surveillance System.

Database operations based on the PostgreSQL helper pattern used in ai-box-prod.
Schema matches the surveillance PostgreSQL schema with proper relationships.
"""

import os
import sys
import json
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
import logging

# Add the current directory to the Python path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from postgres_helper import get_surveillance_db, execute_query, execute_insert, get_table_count

logger = logging.getLogger(__name__)


# Constants for LPR status values
class LPRStatus:
    """Constants for LPR status values."""
    MATCHED = "matched"
    UNMATCHED = "unmatched"
    OCR_FAILED = "ocr_failed"


class CameraFrameMaster:
    """
    Camera Frame Master table operations.
    Central table containing all camera frames with links to child detection tables.
    """
    
    @staticmethod
    def create(camera_id: str, frame_id: str, timestamp: datetime, 
               faces_fk: Optional[int] = None, weapons_fk: Optional[int] = None,
               lpr_fk: Optional[int] = None, objects_fk: Optional[int] = None,
               caption: Optional[str] = None, behavior: Optional[str] = None) -> int:
        """
        Create a new master frame record with foreign key links to child tables.
        
        Args:
            camera_id: Camera identifier
            frame_id: Unique frame identifier
            timestamp: Frame timestamp
            faces_fk: Foreign key to faces table PKID
            weapons_fk: Foreign key to weapons table PKID
            lpr_fk: Foreign key to lpr table PKID
            objects_fk: Foreign key to objects table PKID
            caption: Optional Pixtral caption
            behavior: Optional behavior analysis
            
        Returns:
            PKID of created record
        """
        query = """
            INSERT INTO camera_frame_master (camera_id, frame_id, timestamp, faces_fk, weapons_fk, lpr_fk, objects_fk, caption, behavior)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        return execute_insert(query, (camera_id, frame_id, timestamp, faces_fk, weapons_fk, lpr_fk, objects_fk, caption, behavior))
    
    @staticmethod
    def update_foreign_keys(frame_id: str, faces_fk: Optional[int] = None, 
                           weapons_fk: Optional[int] = None, lpr_fk: Optional[int] = None,
                           objects_fk: Optional[int] = None) -> bool:
        """
        Update foreign key links in master frame record.
        
        Args:
            frame_id: Frame identifier
            faces_fk: Foreign key to faces table PKID
            weapons_fk: Foreign key to weapons table PKID
            lpr_fk: Foreign key to lpr table PKID
            objects_fk: Foreign key to objects table PKID
            
        Returns:
            True if update successful
        """
        try:
            db = get_surveillance_db()
            with db.get_connection() as conn:
                with conn.cursor() as cur:
                    query = """
                        UPDATE camera_frame_master 
                        SET faces_fk = %s, weapons_fk = %s, lpr_fk = %s, objects_fk = %s, updated_at = CURRENT_TIMESTAMP
                        WHERE frame_id = %s
                    """
                    cur.execute(query, (faces_fk, weapons_fk, lpr_fk, objects_fk, frame_id))
                    return cur.rowcount > 0
        except Exception as e:
            print(f"Error updating foreign keys: {e}")
            return False
    
    @staticmethod
    def get_by_frame_id(frame_id: str) -> Optional[Dict[str, Any]]:
        """Get frame by frame_id."""
        query = "SELECT * FROM camera_frame_master WHERE frame_id = %s"
        result = execute_query(query, (frame_id,), fetch='one')
        if result:
            return {
                'pkid': result[0], 'camera_id': result[1], 'frame_id': result[2],
                'timestamp': result[3], 'faces_fk': result[4], 'weapons_fk': result[5],
                'lpr_fk': result[6], 'objects_fk': result[7], 'caption': result[8], 
                'behavior': result[9], 'created_at': result[10], 'updated_at': result[11]
            }
        return None
    
    @staticmethod
    def get_uncaptioned_frames(camera_id: str, limit: int = 15, after_pkid: int = 0) -> List[Dict[str, Any]]:
        """
        Get uncaptioned frames for a camera.
        
        Args:
            camera_id: Camera identifier
            limit: Maximum number of frames
            after_pkid: Only get frames with PKID > this value
            
        Returns:
            List of frame dictionaries
        """
        query = """
            SELECT pkid, camera_id, frame_id, timestamp, caption
            FROM camera_frame_master 
            WHERE camera_id = %s AND caption IS NULL AND pkid > %s
            ORDER BY pkid 
            LIMIT %s
        """
        results = execute_query(query, (camera_id, after_pkid, limit))
        
        frames = []
        for result in results:
            frames.append({
                'pkid': result[0],
                'camera_id': result[1],
                'frame_id': result[2],
                'timestamp': result[3],
                'caption': result[4]
            })
        return frames
    
    @staticmethod
    def update_caption(frame_id: str, caption: str, analysis: Optional[Dict] = None, 
                      embeddings: Optional[List[float]] = None) -> bool:
        """
        Update caption, analysis, and embeddings for a frame.
        
        Args:
            frame_id: Frame identifier
            caption: Caption text to store
            analysis: Complete Pixtral analysis JSON
            embeddings: Caption embeddings vector
            
        Returns:
            True if update successful
        """
        db = get_surveillance_db()
        try:
            with db.get_connection() as conn:
                with conn.cursor() as cur:
                    # Convert embeddings to JSON string format (since using TEXT column)
                    embedding_text = None
                    if embeddings:
                        embedding_text = json.dumps(embeddings)
                    
                    cur.execute("""
                        UPDATE camera_frame_master 
                        SET caption = %s, 
                            pixtral_analysis = %s,
                            caption_embedding = %s,
                            updated_at = CURRENT_TIMESTAMP
                        WHERE frame_id = %s
                    """, (
                        caption, 
                        json.dumps(analysis) if analysis else None,
                        embedding_text,
                        frame_id
                    ))
                    
                    return cur.rowcount > 0
        except Exception as e:
            logger.error(f"Error updating caption: {e}")
            return False
    
    @staticmethod
    def get_active_cameras() -> List[str]:
        """Get list of cameras with uncaptioned frames."""
        query = """
            SELECT DISTINCT camera_id 
            FROM camera_frame_master 
            WHERE caption IS NULL
        """
        results = execute_query(query)
        return [result[0] for result in results]
    
    @staticmethod
    def get_camera_stats(camera_id: str) -> Dict[str, Any]:
        """Get statistics for a camera."""
        query = "SELECT * FROM get_camera_stats(%s)"
        result = execute_query(query, (camera_id,), fetch='one')
        if result:
            return {
                'camera_id': result[0],
                'total_frames': result[1],
                'captioned_frames': result[2],
                'uncaptioned_frames': result[3],
                'total_faces': result[4],
                'total_weapons': result[5],
                'total_lpr': result[6],
                'first_frame_time': result[7],
                'last_frame_time': result[8]
            }
        return {}


class Faces:
    """Face recognition detection results."""
    
    @staticmethod
    def create(face_id: str, frame_id: str, clip_id: Optional[str] = None,
               frame_path: Optional[str] = None, clip_path: Optional[str] = None,
               conf_interval: Optional[float] = None) -> int:
        """Create a new face detection record."""
        query = """
            INSERT INTO faces (face_id, frame_id, clip_id, frame_path, clip_path, conf_interval)
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        return execute_insert(query, (face_id, frame_id, clip_id, frame_path, clip_path, conf_interval))
    
    @staticmethod
    def get_by_frame_id(frame_id: str) -> List[Dict[str, Any]]:
        """Get all face detections for a frame."""
        query = "SELECT * FROM faces WHERE frame_id = %s"
        results = execute_query(query, (frame_id,))
        
        faces = []
        for result in results:
            faces.append({
                'pkid': result[0], 'face_id': result[1], 'frame_id': result[2],
                'clip_id': result[3], 'frame_path': result[4], 'clip_path': result[5],
                'conf_interval': result[6], 'created_at': result[7]
            })
        return faces


class Weapons:
    """Weapon detection results."""
    
    @staticmethod
    def create(weapon: str, frame_id: str, clip_id: Optional[str] = None,
               frame_path: Optional[str] = None, clip_path: Optional[str] = None,
               conf_interval: Optional[float] = None) -> int:
        """Create a new weapon detection record."""
        query = """
            INSERT INTO weapons (weapon, frame_id, clip_id, frame_path, clip_path, conf_interval)
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        return execute_insert(query, (weapon, frame_id, clip_id, frame_path, clip_path, conf_interval))
    
    @staticmethod
    def get_by_frame_id(frame_id: str) -> List[Dict[str, Any]]:
        """Get all weapon detections for a frame."""
        query = "SELECT * FROM weapons WHERE frame_id = %s"
        results = execute_query(query, (frame_id,))
        
        weapons = []
        for result in results:
            weapons.append({
                'pkid': result[0], 'weapon': result[1], 'frame_id': result[2],
                'clip_id': result[3], 'frame_path': result[4], 'clip_path': result[5],
                'conf_interval': result[6], 'created_at': result[7]
            })
        return weapons


class LPR:
    """License Plate Recognition results."""
    
    @staticmethod
    def create(frame_id: str, plate_number: Optional[str] = None, 
               stopwords: Optional[str] = None, full_text: Optional[str] = None,
               status: str = LPRStatus.UNMATCHED, clip_id: Optional[str] = None,
               frame_path: Optional[str] = None, clip_path: Optional[str] = None,
               conf_interval: Optional[float] = None) -> int:
        """Create a new LPR detection record."""
        query = """
            INSERT INTO lpr (plate_number, stopwords, full_text, status, frame_id, 
                           clip_id, frame_path, clip_path, conf_interval)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        return execute_insert(query, (plate_number, stopwords, full_text, status, frame_id,
                                    clip_id, frame_path, clip_path, conf_interval))
    
    @staticmethod
    def get_by_frame_id(frame_id: str) -> List[Dict[str, Any]]:
        """Get all LPR detections for a frame."""
        query = "SELECT * FROM lpr WHERE frame_id = %s"
        results = execute_query(query, (frame_id,))
        
        lprs = []
        for result in results:
            lprs.append({
                'pkid': result[0], 'plate_number': result[1], 'stopwords': result[2],
                'full_text': result[3], 'status': result[4], 'frame_id': result[5],
                'clip_id': result[6], 'frame_path': result[7], 'clip_path': result[8],
                'conf_interval': result[9], 'created_at': result[10]
            })
        return lprs


class Objects:
    """Generic object detection results (future use)."""
    
    @staticmethod
    def create(object_type: str, frame_id: str, clip_id: Optional[str] = None,
               frame_path: Optional[str] = None, clip_path: Optional[str] = None,
               conf_interval: Optional[float] = None) -> int:
        """Create a new object detection record."""
        query = """
            INSERT INTO objects (object_type, frame_id, clip_id, frame_path, clip_path, conf_interval)
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        return execute_insert(query, (object_type, frame_id, clip_id, frame_path, clip_path, conf_interval))


def create_database_engine(database_config):
    """
    Create database connection using PostgreSQL helper.
    
    Args:
        database_config: Dictionary with database configuration
        
    Returns:
        PostgreSQL helper instance
    """
    if database_config['type'] == 'postgresql':
        return get_surveillance_db()
    else:
        raise ValueError(f"Unsupported database type: {database_config['type']}. Use 'postgresql'.")


def create_session(engine):
    """
    Create a context manager for database operations.
    
    Args:
        engine: PostgreSQL helper instance
        
    Returns:
        Database connection context manager
    """
    return engine.get_connection()


def init_database(engine):
    """
    Initialize database schema using PostgreSQL schema file.
    
    Args:
        engine: PostgreSQL helper instance (not used, schema is initialized separately)
    """
    from postgres_helper import init_surveillance_database
    
    # Get schema file path
    schema_file = Path(__file__).parent / "schema_surveillance_postgres.sql"
    
    try:
        init_surveillance_database(schema_file)
        print("✅ Surveillance database schema initialized successfully!")
    except Exception as e:
        logger.error(f"Error initializing database: {e}")
        raise


def get_database_stats() -> Dict[str, Any]:
    """Get overall database statistics."""
    stats = {
        'camera_frame_master': get_table_count('camera_frame_master'),
        'faces': get_table_count('faces'),
        'weapons': get_table_count('weapons'),
        'lpr': get_table_count('lpr'),
        'objects': get_table_count('objects')
    }
    
    # Get additional stats
    query = """
        SELECT 
            COUNT(DISTINCT camera_id) as unique_cameras,
            COUNT(CASE WHEN caption IS NOT NULL THEN 1 END) as captioned_frames,
            COUNT(CASE WHEN caption IS NULL THEN 1 END) as uncaptioned_frames
        FROM camera_frame_master
    """
    result = execute_query(query, fetch='one')
    if result:
        stats.update({
            'unique_cameras': result[0],
            'captioned_frames': result[1],
            'uncaptioned_frames': result[2]
        })
    
    return stats
