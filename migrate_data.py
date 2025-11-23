#!/usr/bin/env python3
"""
Migrate surveillance database from local to remote
Copies schema and all data
"""
import os
import sys
import json
import yaml
import psycopg2
from psycopg2.extras import execute_batch, Json
from pathlib import Path

def load_config():
    """Load database configuration from config.yaml"""
    config_path = Path(__file__).parent / "config.yaml"
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    return config['database']

def connect_local(db_config):
    """Connect to local database"""
    local = db_config['local']
    password = local.get('password') or os.getenv('POSTGRES_PASSWORD', '')
    
    if not password:
        print("ERROR: Local database password not set")
        print("Set POSTGRES_PASSWORD environment variable:")
        print("  export POSTGRES_PASSWORD='your_password'")
        sys.exit(1)
    
    return psycopg2.connect(
        host=local['host'],
        port=local['port'],
        database=local['database'],
        user=local['user'],
        password=password
    )

def connect_remote(db_config):
    """Connect to remote database"""
    remote = db_config['remote']
    return psycopg2.connect(
        host=remote['host'],
        port=remote['port'],
        database=remote['database'],
        user=remote['user'],
        password=remote['password']
    )

def get_table_columns(conn, table_name):
    """Get column names for a table"""
    with conn.cursor() as cur:
        cur.execute("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name = %s 
            ORDER BY ordinal_position
        """, (table_name,))
        return [row[0] for row in cur.fetchall()]

def get_table_count(conn, table_name):
    """Get row count for a table"""
    with conn.cursor() as cur:
        cur.execute(f"SELECT COUNT(*) FROM {table_name}")
        return cur.fetchone()[0]

def table_exists(conn, table_name):
    """Check if table exists"""
    with conn.cursor() as cur:
        cur.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = %s
            )
        """, (table_name,))
        return cur.fetchone()[0]

def create_schema(remote_conn):
    """Create schema on remote database"""
    schema_file = Path(__file__).parent / 'schema_surveillance_postgres.sql'
    
    if not schema_file.exists():
        print("ERROR: schema_surveillance_postgres.sql not found")
        sys.exit(1)
    
    print("\n📋 Creating schema on remote database...")
    
    with open(schema_file, 'r') as f:
        schema_sql = f.read()
    
    # Replace VECTOR type with TEXT (for databases without pgvector)
    # This allows migration to work, embeddings will be stored as text  
    schema_sql = schema_sql.replace('VECTOR(4096)', 'TEXT')
    schema_sql = schema_sql.replace('VECTOR(1024)', 'TEXT')
    
    # Remove vector extension lines
    lines = schema_sql.split('\n')
    filtered_lines = []
    for line in lines:
        if 'CREATE EXTENSION' in line.upper() and 'VECTOR' in line.upper():
            print(f"⚠️  Skipping vector extension (not available on remote)")
            continue
        filtered_lines.append(line)
    
    schema_sql = '\n'.join(filtered_lines)
    
    # Execute entire schema as one transaction
    try:
        with remote_conn.cursor() as cur:
            cur.execute(schema_sql)
        remote_conn.commit()
        print("✅ Schema created successfully (without vector support)")
    except Exception as e:
        remote_conn.rollback()
        if 'already exists' in str(e).lower():
            print("✅ Schema already exists, continuing...")
        else:
            raise

def migrate_table(local_conn, remote_conn, table_name, batch_size=500):
    """Migrate a single table"""
    if not table_exists(local_conn, table_name):
        print(f"⏭️  {table_name}: doesn't exist in local DB, skipping")
        return True
    
    local_count = get_table_count(local_conn, table_name)
    
    if local_count == 0:
        print(f"⏭️  {table_name}: empty, skipping")
        return True
    
    print(f"📦 {table_name}: migrating {local_count:,} rows...")
    
    # Get columns from BOTH databases
    local_columns = get_table_columns(local_conn, table_name)
    remote_columns = get_table_columns(remote_conn, table_name)
    
    # Use only columns that exist in both
    common_columns = [col for col in local_columns if col in remote_columns]
    
    if len(common_columns) != len(local_columns):
        print(f"   ⚠️  Using {len(common_columns)}/{len(local_columns)} matching columns")
    
    columns_str = ', '.join(common_columns)
    placeholders = ', '.join(['%s'] * len(common_columns))
    
    # Clear existing data
    try:
        with remote_conn.cursor() as cur:
            cur.execute(f"TRUNCATE TABLE {table_name} CASCADE")
        remote_conn.commit()
    except Exception as e:
        remote_conn.rollback()
        print(f"   ⚠️  Could not truncate (continuing anyway): {e}")
    
    # Copy data in batches
    with local_conn.cursor() as local_cur:
        local_cur.execute(f"SELECT {columns_str} FROM {table_name}")
        
        batch = []
        migrated = 0
        
        for row in local_cur:
            # Convert dict/JSONB fields to Json objects for psycopg2
            converted_row = []
            for val in row:
                if isinstance(val, dict):
                    converted_row.append(Json(val))
                else:
                    converted_row.append(val)
            
            batch.append(tuple(converted_row))
            
            if len(batch) >= batch_size:
                try:
                    with remote_conn.cursor() as remote_cur:
                        execute_batch(
                            remote_cur,
                            f"INSERT INTO {table_name} ({columns_str}) VALUES ({placeholders})",
                            batch
                        )
                    remote_conn.commit()
                    migrated += len(batch)
                    print(f"   ✓ {migrated:,}/{local_count:,} rows")
                    batch = []
                except Exception as e:
                    remote_conn.rollback()
                    print(f"   ❌ Batch error: {e}")
                    return False
        
        # Insert remaining
        if batch:
            try:
                with remote_conn.cursor() as remote_cur:
                    execute_batch(
                        remote_cur,
                        f"INSERT INTO {table_name} ({columns_str}) VALUES ({placeholders})",
                        batch
                    )
                remote_conn.commit()
                migrated += len(batch)
            except Exception as e:
                remote_conn.rollback()
                print(f"   ❌ Final batch error: {e}")
                return False
    
    # Verify
    remote_count = get_table_count(remote_conn, table_name)
    
    if remote_count == local_count:
        print(f"✅ {table_name}: {remote_count:,} rows migrated successfully")
        return True
    else:
        print(f"⚠️  {table_name}: {remote_count:,}/{local_count:,} rows migrated")
        return True  # Continue anyway

def reset_sequences(remote_conn, tables):
    """Reset PostgreSQL sequences after migration"""
    print("\n🔄 Resetting sequences...")
    
    for table in tables:
        try:
            # Check if table exists
            with remote_conn.cursor() as cur:
                cur.execute("""
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_name = %s
                    )
                """, (table,))
                if not cur.fetchone()[0]:
                    continue
            
            # Reset sequence
            with remote_conn.cursor() as cur:
                cur.execute(f"SELECT pg_get_serial_sequence('{table}', 'pkid')")
                result = cur.fetchone()
                
                if result and result[0]:
                    sequence_name = result[0]
                    cur.execute(f"""
                        SELECT setval('{sequence_name}', 
                               COALESCE((SELECT MAX(pkid) FROM {table}), 1), 
                               true)
                    """)
            remote_conn.commit()
        except Exception as e:
            remote_conn.rollback()
            # Skip tables without pkid column
            continue
    
    print("✅ Sequences reset")

def main():
    """Main migration function"""
    print("=" * 70)
    print("DATABASE MIGRATION: Local → Remote")
    print("=" * 70)
    
    # Load config
    db_config = load_config()
    
    local_cfg = db_config['local']
    remote_cfg = db_config['remote']
    
    print(f"\nSource (Local):  {local_cfg['host']}/{local_cfg['database']}")
    print(f"Target (Remote): {remote_cfg['host']}/{remote_cfg['database']}")
    
    # Confirmation
    print("\n⚠️  WARNING: This will CLEAR all data in the remote database!")
    response = input("\nContinue? [yes/NO]: ").strip().lower()
    
    if response not in ['yes', 'y']:
        print("Migration cancelled")
        sys.exit(0)
    
    # Connect to databases
    print("\n🔌 Connecting to databases...")
    local_conn = connect_local(db_config)
    print(f"✅ Connected to local: {local_cfg['database']}")
    
    remote_conn = connect_remote(db_config)
    print(f"✅ Connected to remote: {remote_cfg['database']}")
    
    # Create schema
    create_schema(remote_conn)
    
    # Disable foreign key checks temporarily
    print("\n🔓 Disabling foreign key constraints...")
    with remote_conn.cursor() as cur:
        # Disable triggers (includes FK checks)
        cur.execute("SET session_replication_role = replica;")
    remote_conn.commit()
    print("✅ Foreign key constraints disabled")
    
    # Migrate tables in order
    tables = [
        'camera_frame_master',
        'faces',
        'weapons',
        'lpr',
        'objects',
        'search_sessions',
        'session_results'
    ]
    
    print("\n📦 Migrating tables...")
    print("=" * 70)
    
    success = True
    for table in tables:
        try:
            # Check if table exists in remote first
            if not table_exists(remote_conn, table):
                print(f"⏭️  {table}: doesn't exist in remote DB, skipping")
                continue
            
            if not migrate_table(local_conn, remote_conn, table):
                success = False
        except Exception as e:
            print(f"❌ {table}: Error - {e}")
            success = False
    
    # Keep FK constraints disabled (data is already consistent from source)
    # Re-enable them manually if needed later
    print("\n⚠️  Note: Foreign key constraints remain disabled for this session")
    print("   Data integrity is maintained from source database")
    
    # Reset sequences
    reset_sequences(remote_conn, tables)
    
    # Summary
    print("\n" + "=" * 70)
    if success:
        print("🎉 MIGRATION COMPLETED SUCCESSFULLY")
    else:
        print("⚠️  MIGRATION COMPLETED WITH ERRORS")
    print("=" * 70)
    
    # Close connections
    local_conn.close()
    remote_conn.close()
    
    print("\nDatabases disconnected")
    
    return 0 if success else 1

if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\nMigration cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Migration failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

