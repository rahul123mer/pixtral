#!/usr/bin/env python3
"""
Complete system test for Pixtral Surveillance System.

This script tests the entire workflow:
1. Database setup
2. JSON file ingestion  
3. Pixtral captioning
4. Data verification
"""

import os
import sys
import json
import shutil
import tempfile
from pathlib import Path

# Add the current directory to the Python path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from models import create_database_engine, CameraFrameMaster, get_database_stats
from db_setup import setup_database, query_sample_data
from main import SurveillancePoller
from pixtral_worker import PixtralWorker
from state_manager import create_initial_state_files


def create_test_environment():
    """Create a temporary test environment."""
    # Create temporary directory
    test_dir = tempfile.mkdtemp(prefix="pixtral_test_")
    print(f"📁 Created test directory: {test_dir}")
    
    # Create data folders
    data_folders = {
        'fr': os.path.join(test_dir, 'data', 'fr'),
        'lpr': os.path.join(test_dir, 'data', 'lpr-cto'),
        'weapon': os.path.join(test_dir, 'data', 'prison-ai')
    }
    
    for folder in data_folders.values():
        os.makedirs(folder, exist_ok=True)
    
    # Create test configuration for PostgreSQL
    config = {
        'folders': data_folders,
        'database': {
            'type': 'postgresql',
            'host': 'localhost',
            'port': 5432,
            'user': 'aibox_user', 
            'database': 'surveillance_test'  # Use a test database
        },
        'pixtral': {
            'batch_size': 5,
            'context_prompt': 'Test surveillance frame description.',
            'state_file': os.path.join(test_dir, 'pixtral_state.json'),
            'enabled': True
        },
        'polling': {
            'interval_seconds': 1,
            'state_file': os.path.join(test_dir, 'state.json'),
            'max_files_per_scan': 10,
            'file_extensions': ['.json']
        },
        'logging': {
            'level': 'INFO',
            'file': os.path.join(test_dir, 'test.log'),
            'format': '%(asctime)s - %(levelname)s - %(message)s'
        },
        'error_handling': {
            'continue_on_json_error': True,
            'continue_on_db_error': False,
            'max_consecutive_errors': 3
        },
        'validation': {
            'require_camera_id': True,
            'require_frame_id': True,
            'require_timestamp': True
        },
        'development': {
            'mock_pixtral': True
        }
    }
    
    # Write test config
    config_path = os.path.join(test_dir, 'config.yaml')
    import yaml
    with open(config_path, 'w') as f:
        yaml.dump(config, f, default_flow_style=False)
    
    return test_dir, config_path, data_folders


def create_test_data(data_folders):
    """Create test JSON files in the data folders."""
    print("📝 Creating test JSON files...")
    
    # Face Recognition test data
    fr_data = {
        "camera_id": "TEST_CAM01",
        "frame_id": "test_frame_001",
        "timestamp": "2025-10-27T12:00:00Z",
        "detection_type": "face_recognition",
        "detections": [
            {
                "face_id": "TEST_PERSON_001",
                "confidence": 0.95,
                "frame_path": "/test/frames/frame_001.jpg",
                "clip_path": "/test/clips/clip_001.mp4",
                "clip_id": "test_clip_001"
            }
        ]
    }
    
    fr_file = os.path.join(data_folders['fr'], '2025-10-27T12_00_00_TEST_CAM01.json')
    with open(fr_file, 'w') as f:
        json.dump(fr_data, f, indent=2)
    
    # LPR test data
    lpr_data = {
        "camera_id": "TEST_CAM02",
        "frame_id": "test_frame_002",
        "timestamp": "2025-10-27T12:01:00Z",
        "detection_type": "license_plate_recognition",
        "detections": [
            {
                "plate_number": "TEST123",
                "full_text": "TEST123",
                "status": "matched",
                "confidence": 0.92,
                "frame_path": "/test/frames/frame_002.jpg",
                "clip_path": "/test/clips/clip_002.mp4",
                "clip_id": "test_clip_002"
            }
        ]
    }
    
    lpr_file = os.path.join(data_folders['lpr'], '2025-10-27T12_01_00_TEST_CAM02.json')
    with open(lpr_file, 'w') as f:
        json.dump(lpr_data, f, indent=2)
    
    # Weapon detection test data
    weapon_data = {
        "camera_id": "TEST_CAM03",
        "frame_id": "test_frame_003",
        "timestamp": "2025-10-27T12:02:00Z",
        "detection_type": "weapon_detection",
        "detections": [
            {
                "weapon_type": "test_weapon",
                "confidence": 0.88,
                "frame_path": "/test/frames/frame_003.jpg",
                "clip_path": "/test/clips/clip_003.mp4",
                "clip_id": "test_clip_003"
            }
        ]
    }
    
    weapon_file = os.path.join(data_folders['weapon'], '2025-10-27T12_02_00_TEST_CAM03.json')
    with open(weapon_file, 'w') as f:
        json.dump(weapon_data, f, indent=2)
    
    print(f"✅ Created 3 test JSON files")
    return [fr_file, lpr_file, weapon_file]


def test_database_setup(config_path):
    """Test PostgreSQL database initialization."""
    print("\n🗄️ Testing PostgreSQL database setup...")
    
    try:
        # Setup database
        db = setup_database(config_path)
        print("✅ Database setup successful")
        
        # Test connection
        with db.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                result = cur.fetchone()
        
        if result and result[0] == 1:
            print("✅ Database connection verified")
            return db
        else:
            print("❌ Database connection test failed")
            return None
            
    except Exception as e:
        print(f"❌ Database setup failed: {e}")
        print("   Make sure PostgreSQL is running and POSTGRES_PASSWORD is set")
        return None


def test_polling_service(config_path):
    """Test the polling service."""
    print("\n🔄 Testing polling service...")
    
    try:
        # Create poller
        poller = SurveillancePoller(config_path)
        
        # Run single poll cycle
        results = poller._single_poll_cycle()
        print(f"✅ Polling completed: {results}")
        
        # Verify data was inserted using database stats
        stats = get_database_stats()
        print(f"📊 Master frames inserted: {stats.get('camera_frame_master', 0)}")
        print(f"📊 Detections: FR={stats.get('faces', 0)}, LPR={stats.get('lpr', 0)}, Weapons={stats.get('weapons', 0)}")
        
        return stats.get('camera_frame_master', 0) > 0
        
    except Exception as e:
        print(f"❌ Polling service test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_pixtral_worker(config_path):
    """Test the Pixtral worker."""
    print("\n🤖 Testing Pixtral worker...")
    
    try:
        # Create worker
        worker = PixtralWorker(config_path)
        
        # Run single captioning cycle
        results = worker.run_once()
        print(f"✅ Pixtral captioning completed: {results}")
        
        # Verify captions were added using database stats
        stats = get_database_stats()
        captioned_frames = stats.get('captioned_frames', 0)
        total_frames = stats.get('camera_frame_master', 0)
        
        print(f"📊 Captioned frames: {captioned_frames}/{total_frames}")
        
        # Show sample captions using the database helper
        with worker.db.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT camera_id, caption
                    FROM camera_frame_master 
                    WHERE caption IS NOT NULL 
                    LIMIT 3
                """)
                sample_frames = cur.fetchall()
                
                for camera_id, caption in sample_frames:
                    print(f"📝 {camera_id}: {caption[:60]}...")
        
        return captioned_frames > 0
        
    except Exception as e:
        print(f"❌ Pixtral worker test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_state_management(config_path, test_dir):
    """Test state file management."""
    print("\n💾 Testing state management...")
    
    try:
        state_file = os.path.join(test_dir, 'state.json')
        pixtral_state_file = os.path.join(test_dir, 'pixtral_state.json')
        
        # Check if state files exist and contain data
        if os.path.exists(state_file):
            with open(state_file, 'r') as f:
                state_data = json.load(f)
            print(f"✅ Polling state: {state_data}")
        
        if os.path.exists(pixtral_state_file):
            with open(pixtral_state_file, 'r') as f:
                pixtral_state = json.load(f)
            print(f"✅ Pixtral state: {pixtral_state}")
        
        return True
        
    except Exception as e:
        print(f"❌ State management test failed: {e}")
        return False


def run_complete_system_test():
    """Run the complete system test."""
    print("🚀 Starting Pixtral Surveillance PostgreSQL System Test")
    print("=" * 60)
    
    # Check if PostgreSQL credentials are available
    if not os.getenv('POSTGRES_PASSWORD'):
        print("❌ POSTGRES_PASSWORD environment variable is required for testing")
        print("\nTo run tests, set up PostgreSQL credentials:")
        print("  export POSTGRES_PASSWORD=your_password")
        print("  export POSTGRES_HOST=localhost  # optional")
        print("  export POSTGRES_USER=aibox_user  # optional")
        print("\nOr copy ENV_TEMPLATE.txt to .env and configure your settings")
        return False
    
    test_dir = None
    
    try:
        # 1. Create test environment
        test_dir, config_path, data_folders = create_test_environment()
        
        print(f"📁 Test environment created: {test_dir}")
        print(f"🔧 Using PostgreSQL test database: surveillance_test")
        
        # 2. Create test data
        test_files = create_test_data(data_folders)
        
        # 3. Test database setup
        db = test_database_setup(config_path)
        if not db:
            return False
        
        # 4. Test polling service
        if not test_polling_service(config_path):
            return False
        
        # 5. Test Pixtral worker
        if not test_pixtral_worker(config_path):
            return False
        
        # 6. Test state management
        if not test_state_management(config_path, test_dir):
            return False
        
        print("\n" + "=" * 60)
        print("🎉 ALL TESTS PASSED! PostgreSQL System is working correctly.")
        print("=" * 60)
        
        return True
        
    except Exception as e:
        print(f"\n❌ System test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        # Cleanup
        if test_dir and os.path.exists(test_dir):
            print(f"\n🧹 Cleaning up test directory: {test_dir}")
            shutil.rmtree(test_dir)


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Pixtral Surveillance System Test")
    parser.add_argument('--keep-temp', action='store_true', help='Keep temporary test directory')
    
    args = parser.parse_args()
    
    success = run_complete_system_test()
    
    if success:
        print("\n✅ System test completed successfully!")
        print("\nNext steps:")
        print("1. Update config.yaml with your actual folder paths")
        print("2. Run: python db_setup.py")
        print("3. Start services: python main.py")
        print("4. Start captioning: python pixtral_worker.py --continuous")
        sys.exit(0)
    else:
        print("\n❌ System test failed!")
        sys.exit(1)


if __name__ == "__main__":
    main()
