"""
Database setup script for Pixtral Surveillance System.

This script initializes the PostgreSQL database schema and provides utilities
for database management and testing using the PostgreSQL helper pattern.
"""

import os
import sys
import yaml
from datetime import datetime
from typing import Dict, Any

# Add the current directory to the Python path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from models import (
    CameraFrameMaster, 
    Faces, 
    Weapons, 
    LPR, 
    Objects,
    LPRStatus,
    create_database_engine,
    init_database,
    get_database_stats
)
from postgres_helper import get_surveillance_db, init_surveillance_database


def load_config(config_path="config.yaml"):
    """Load configuration from YAML file."""
    try:
        with open(config_path, 'r') as file:
            config = yaml.safe_load(file)
        return config
    except FileNotFoundError:
        print(f"Error: Configuration file '{config_path}' not found.")
        sys.exit(1)
    except yaml.YAMLError as e:
        print(f"Error parsing YAML configuration: {e}")
        sys.exit(1)


def setup_database(config_path="config.yaml"):
    """
    Set up the PostgreSQL surveillance database by creating all tables.
    
    Args:
        config_path: Path to the configuration file
    """
    print("Setting up Pixtral Surveillance PostgreSQL Database...")
    
    # Load configuration
    config = load_config(config_path)
    database_config = config['database']
    
    if database_config['type'] != 'postgresql':
        print(f"❌ Error: Only PostgreSQL is supported. Found: {database_config['type']}")
        sys.exit(1)
    
    # Initialize PostgreSQL database with schema
    try:
        from pathlib import Path
        schema_file = Path(__file__).parent / "schema_surveillance_postgres.sql"
        
        init_surveillance_database(schema_file)
        print(f"✅ PostgreSQL database setup completed successfully!")
        print(f"   Database type: {database_config['type']}")
        print(f"   Database name: {database_config['database']}")
        print(f"   Host: {database_config['host']}:{database_config['port']}")
        
        # Get database helper
        db = get_surveillance_db()
        
        # Verify tables were created
        with db.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT table_name 
                    FROM information_schema.tables 
                    WHERE table_schema = 'public' 
                    AND table_type = 'BASE TABLE'
                    ORDER BY table_name
                """)
                tables = [row[0] for row in cur.fetchall()]
                print(f"   Created tables: {', '.join(tables)}")
        
        return db
        
    except Exception as e:
        print(f"❌ Error setting up database: {e}")
        print("\nTroubleshooting:")
        print("1. Ensure PostgreSQL is running")
        print("2. Check POSTGRES_PASSWORD environment variable is set")
        print("3. Verify database user has CREATE DATABASE privileges")
        print("4. Check connection settings in config.yaml")
        sys.exit(1)


def insert_sample_data(db):
    """Insert sample data for testing purposes."""
    print("\nInserting sample data...")
    
    try:
        # Create a sample master frame
        frame_id = "frame_2025_10_27_12_00_00_001"
        camera_id = "CAM01"
        timestamp = datetime.now()
        
        master_frame_pkid = CameraFrameMaster.create(
            camera_id=camera_id,
            frame_id=frame_id,
            timestamp=timestamp,
            caption=None  # Will be filled by Pixtral worker
        )
        
        # Add a face detection
        face_pkid = Faces.create(
            face_id="PERSON_001",
            frame_id=frame_id,
            clip_id="clip_001",
            frame_path="/data/frames/CAM01/frame_001.jpg",
            clip_path="/data/clips/CAM01/clip_001.mp4",
            conf_interval=0.92
        )
        
        # Add a weapon detection
        weapon_pkid = Weapons.create(
            weapon="knife",
            frame_id=frame_id,
            clip_id="clip_001",
            frame_path="/data/frames/CAM01/frame_001.jpg",
            clip_path="/data/clips/CAM01/clip_001.mp4",
            conf_interval=0.87
        )
        
        # Add an LPR detection
        lpr_pkid = LPR.create(
            frame_id=frame_id,
            plate_number="ABC123",
            full_text="ABC123",
            status=LPRStatus.MATCHED,
            clip_id="clip_001",
            frame_path="/data/frames/CAM01/frame_001.jpg",
            clip_path="/data/clips/CAM01/clip_001.mp4",
            conf_interval=0.95
        )
        
        print("✅ Sample data inserted successfully!")
        print(f"   Master frame PKID: {master_frame_pkid}")
        print(f"   Frame GUID: {frame_id}")
        print(f"   Face detection PKID: {face_pkid}")
        print(f"   Weapon detection PKID: {weapon_pkid}")
        print(f"   LPR detection PKID: {lpr_pkid}")
        
    except Exception as e:
        print(f"❌ Error inserting sample data: {e}")
        raise


def query_sample_data(db):
    """Query and display sample data."""
    print("\nQuerying sample data...")
    
    try:
        # Get database statistics
        stats = get_database_stats()
        print(f"\n📊 Database Statistics:")
        for table, count in stats.items():
            print(f"   {table}: {count} records")
        
        # Query recent frames with their detections
        with db.get_connection() as conn:
            with conn.cursor() as cur:
                # Get recent frames
                cur.execute("""
                    SELECT pkid, camera_id, frame_id, timestamp, caption
                    FROM camera_frame_master 
                    ORDER BY pkid DESC 
                    LIMIT 5
                """)
                frames = cur.fetchall()
                
                for frame in frames:
                    pkid, camera_id, frame_id, timestamp, caption = frame
                    print(f"\n📹 Frame {pkid}: {frame_id}")
                    print(f"   Camera: {camera_id}")
                    print(f"   Timestamp: {timestamp}")
                    print(f"   Caption: {caption or 'Not captioned yet'}")
                    
                    # Get faces for this frame
                    faces = Faces.get_by_frame_id(frame_id)
                    if faces:
                        print(f"   👤 Faces ({len(faces)}):")
                        for face in faces:
                            print(f"      - {face['face_id']} (conf: {face['conf_interval']})")
                    
                    # Get weapons for this frame
                    weapons = Weapons.get_by_frame_id(frame_id)
                    if weapons:
                        print(f"   🔪 Weapons ({len(weapons)}):")
                        for weapon in weapons:
                            print(f"      - {weapon['weapon']} (conf: {weapon['conf_interval']})")
                    
                    # Get LPR for this frame
                    lprs = LPR.get_by_frame_id(frame_id)
                    if lprs:
                        print(f"   🚗 License Plates ({len(lprs)}):")
                        for lpr in lprs:
                            print(f"      - {lpr['plate_number']} [{lpr['status']}] (conf: {lpr['conf_interval']})")
                    
    except Exception as e:
        print(f"❌ Error querying data: {e}")
        raise


def reset_database(config_path="config.yaml"):
    """Reset the database by dropping and recreating all tables."""
    print("Resetting PostgreSQL surveillance database...")
    
    config = load_config(config_path)
    database_config = config['database']
    
    if database_config['type'] != 'postgresql':
        print(f"❌ Error: Only PostgreSQL is supported. Found: {database_config['type']}")
        sys.exit(1)
    
    try:
        db = get_surveillance_db()
        
        # Drop all tables (in reverse dependency order)
        drop_statements = [
            "DROP TABLE IF EXISTS behavior_analysis CASCADE",
            "DROP TABLE IF EXISTS objects CASCADE", 
            "DROP TABLE IF EXISTS lpr CASCADE",
            "DROP TABLE IF EXISTS weapons CASCADE",
            "DROP TABLE IF EXISTS faces CASCADE",
            "DROP TABLE IF EXISTS processing_status CASCADE",
            "DROP TABLE IF EXISTS system_config CASCADE",
            "DROP TABLE IF EXISTS camera_frame_master CASCADE",
            "DROP VIEW IF EXISTS frame_summary CASCADE",
            "DROP VIEW IF EXISTS uncaptioned_frames CASCADE",
            "DROP FUNCTION IF EXISTS get_camera_stats(VARCHAR(50)) CASCADE",
            "DROP FUNCTION IF EXISTS cleanup_old_data(INTEGER) CASCADE",
            "DROP FUNCTION IF EXISTS update_updated_at_column() CASCADE"
        ]
        
        with db.get_connection() as conn:
            with conn.cursor() as cur:
                for statement in drop_statements:
                    try:
                        cur.execute(statement)
                    except Exception as e:
                        # Ignore errors for objects that don't exist
                        pass
        
        print("✅ All tables dropped")
        
        # Recreate all tables using schema file
        from pathlib import Path
        schema_file = Path(__file__).parent / "schema_surveillance_postgres.sql"
        init_surveillance_database(schema_file)
        print("✅ Database reset completed!")
        
        return db
        
    except Exception as e:
        print(f"❌ Error resetting database: {e}")
        print("\nTroubleshooting:")
        print("1. Ensure PostgreSQL is running") 
        print("2. Check POSTGRES_PASSWORD environment variable is set")
        print("3. Verify database connection settings")
        sys.exit(1)


def main():
    """Main function for command-line usage."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Pixtral Surveillance PostgreSQL Database Setup")
    parser.add_argument('--config', default='config.yaml', help='Path to configuration file')
    parser.add_argument('--reset', action='store_true', help='Reset database (drop and recreate tables)')
    parser.add_argument('--sample', action='store_true', help='Insert sample data')
    parser.add_argument('--query', action='store_true', help='Query and display data')
    parser.add_argument('--stats', action='store_true', help='Show database statistics only')
    
    args = parser.parse_args()
    
    try:
        if args.reset:
            db = reset_database(args.config)
        else:
            db = setup_database(args.config)
        
        if args.sample:
            insert_sample_data(db)
        
        if args.query:
            query_sample_data(db)
        
        if args.stats:
            stats = get_database_stats()
            print("\n📊 Database Statistics:")
            for table, count in stats.items():
                print(f"   {table}: {count} records")
    
    except KeyboardInterrupt:
        print("\n❌ Operation cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
