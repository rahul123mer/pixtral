#!/usr/bin/env python3
"""
Quick test script to verify database connection from config.yaml
"""
import sys
import yaml
from pathlib import Path

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

from postgres_helper import get_surveillance_db

def test_connection():
    """Test database connection"""
    print("\n" + "=" * 60)
    print("Testing Database Connection from config.yaml")
    print("=" * 60)
    
    # Load config
    config_path = Path(__file__).parent / "config.yaml"
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    
    db_config = config['database']
    use_remote = db_config.get('use_remote', True)
    
    print(f"\nConfig Setting: use_remote = {use_remote}")
    
    if use_remote:
        remote = db_config['remote']
        print(f"Will connect to: REMOTE")
        print(f"  Host: {remote['host']}")
        print(f"  Database: {remote['database']}")
        print(f"  User: {remote['user']}")
    else:
        local = db_config['local']
        print(f"Will connect to: LOCAL")
        print(f"  Host: {local['host']}")
        print(f"  Database: {local['database']}")
        print(f"  User: {local['user']}")
    
    print("\nAttempting connection...")
    
    try:
        db = get_surveillance_db()
        
        with db.get_connection() as conn:
            with conn.cursor() as cur:
                # Test basic query
                cur.execute('SELECT version()')
                version = cur.fetchone()[0]
                print(f"✅ Connected successfully!")
                print(f"PostgreSQL version: {version[:60]}...")
                
                # Check if tables exist
                cur.execute("""
                    SELECT table_name 
                    FROM information_schema.tables 
                    WHERE table_schema = 'public'
                    ORDER BY table_name
                """)
                tables = [row[0] for row in cur.fetchall()]
                
                print(f"\nTables in database: {len(tables)}")
                if tables:
                    for table in tables:
                        print(f"  - {table}")
                    
                    # Try to get counts if camera_frame_master exists
                    if 'camera_frame_master' in tables:
                        cur.execute('SELECT COUNT(*) FROM camera_frame_master')
                        frame_count = cur.fetchone()[0]
                        
                        cur.execute('SELECT COUNT(*) FROM camera_frame_master WHERE caption IS NOT NULL')
                        caption_count = cur.fetchone()[0]
                        
                        print(f"\nDatabase Stats:")
                        print(f"  Total frames: {frame_count:,}")
                        print(f"  Frames with captions: {caption_count:,}")
                else:
                    print("  (No tables found - database is empty)")
                    print("\n⚠️  Note: Run migrate_to_remote_db.py to populate the database")
        
        print("\n" + "=" * 60)
        print("✅ TEST PASSED - Database connection working!")
        print("=" * 60)
        return True
        
    except Exception as e:
        print(f"\n❌ Connection failed: {e}")
        print("\n" + "=" * 60)
        print("❌ TEST FAILED")
        print("=" * 60)
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    success = test_connection()
    sys.exit(0 if success else 1)

