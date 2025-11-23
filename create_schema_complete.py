#!/usr/bin/env python3
"""
Complete Surveillance Database Schema Creator

This single Python script creates the entire surveillance database schema
including all tables, indexes, foreign keys, and constraints.

Usage:
    python create_schema_complete.py
    python create_schema_complete.py --host myserver --database mydb --user myuser
    
Environment Variables:
    POSTGRES_HOST     - Database host (default: localhost)
    POSTGRES_PORT     - Database port (default: 5432)
    POSTGRES_USER     - Database user (default: aibox_user)
    POSTGRES_PASSWORD - Database password (required)
    POSTGRES_DB       - Database name (default: surveillance)
"""

import os
import sys
import argparse
import psycopg2
from psycopg2 import sql
from datetime import datetime

class Colors:
    """ANSI color codes for terminal output"""
    RED = '\033[0;31m'
    GREEN = '\033[0;32m'
    YELLOW = '\033[1;33m'
    BLUE = '\033[0;34m'
    RESET = '\033[0m'

class SurveillanceSchemaCreator:
    def __init__(self):
        self.connection = None
        
    def print_status(self, message):
        print(f"{Colors.GREEN}✅ {message}{Colors.RESET}")
        
    def print_warning(self, message):
        print(f"{Colors.YELLOW}⚠️ {message}{Colors.RESET}")
        
    def print_error(self, message):
        print(f"{Colors.RED}❌ {message}{Colors.RESET}")
        
    def print_info(self, message):
        print(f"{Colors.BLUE}📋 {message}{Colors.RESET}")
        
    def print_banner(self):
        print(f"{Colors.BLUE}")
        print("=" * 60)
        print("   SURVEILLANCE DATABASE SCHEMA CREATOR")
        print("=" * 60)
        print(f"{Colors.RESET}")

    def connect_database(self, host, port, database, user, password):
        """Connect to PostgreSQL database"""
        try:
            self.connection = psycopg2.connect(
                host=host,
                port=port,
                database=database,
                user=user,
                password=password
            )
            self.connection.autocommit = True
            self.print_status(f"Connected to database: {database}@{host}:{port}")
            return True
            
        except psycopg2.Error as e:
            self.print_error(f"Database connection failed: {e}")
            return False

    def execute_sql(self, sql_query, description=""):
        """Execute SQL query with error handling"""
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(sql_query)
                if description:
                    self.print_status(description)
                return True
        except psycopg2.Error as e:
            self.print_error(f"SQL execution failed{f' ({description})' if description else ''}: {e}")
            return False

    def create_extensions(self):
        """Create required PostgreSQL extensions"""
        self.print_info("Creating PostgreSQL extensions...")
        
        extensions = [
            'CREATE EXTENSION IF NOT EXISTS "uuid-ossp";'
        ]
        
        for ext_sql in extensions:
            self.execute_sql(ext_sql)
            
        self.print_status("Extensions created")

    def create_main_tables(self):
        """Create all main tables"""
        self.print_info("Creating main tables...")
        
        # Camera Frame Master Table
        camera_frame_master_sql = """
        CREATE TABLE IF NOT EXISTS camera_frame_master (
            pkid SERIAL PRIMARY KEY,
            camera_id VARCHAR(50) NOT NULL,
            frame_id VARCHAR(255) NOT NULL UNIQUE,
            timestamp TIMESTAMP WITHOUT TIME ZONE NOT NULL,
            faces_fk INTEGER NULL,
            weapons_fk INTEGER NULL,
            lpr_fk INTEGER NULL,
            objects_fk INTEGER NULL,
            caption TEXT NULL,
            caption_embedding TEXT NULL,
            pixtral_analysis JSONB NULL,
            behavior TEXT NULL,
            created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
        );
        """
        
        # Faces Table
        faces_sql = """
        CREATE TABLE IF NOT EXISTS faces (
            pkid SERIAL PRIMARY KEY,
            face_id VARCHAR(255) NULL,
            clip_id VARCHAR(255) NULL,
            frame_path TEXT NULL,
            clip_path TEXT NULL,
            track_id VARCHAR(255) NULL,
            frame_id VARCHAR(255) NULL,
            conf_interval DOUBLE PRECISION NULL,
            created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
        );
        """
        
        # LPR Table
        lpr_sql = """
        CREATE TABLE IF NOT EXISTS lpr (
            pkid SERIAL PRIMARY KEY,
            plate_number VARCHAR(255) NULL,
            clip_id VARCHAR(255) NULL,
            frame_path TEXT NULL,
            clip_path TEXT NULL,
            full_text TEXT NULL,
            status VARCHAR(50) NULL,
            stopwords TEXT NULL,
            frame_id VARCHAR(255) NULL,
            conf_interval DOUBLE PRECISION NULL,
            created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
        );
        """
        
        # Weapons Table
        weapons_sql = """
        CREATE TABLE IF NOT EXISTS weapons (
            pkid SERIAL PRIMARY KEY,
            weapon VARCHAR(255) NULL,
            clip_id VARCHAR(255) NULL,
            frame_path TEXT NULL,
            clip_path TEXT NULL,
            frame_id VARCHAR(255) NULL,
            conf_interval DOUBLE PRECISION NULL,
            created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
        );
        """
        
        # Objects Table
        objects_sql = """
        CREATE TABLE IF NOT EXISTS objects (
            pkid SERIAL PRIMARY KEY,
            object_type VARCHAR(255) NULL,
            clip_id VARCHAR(255) NULL,
            frame_path TEXT NULL,
            clip_path TEXT NULL,
            confidence DOUBLE PRECISION NULL,
            created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
        );
        """
        
        # Processing Status Table
        processing_status_sql = """
        CREATE TABLE IF NOT EXISTS processing_status (
            id SERIAL PRIMARY KEY,
            process_name VARCHAR(100) NOT NULL,
            last_processed_id INTEGER NULL,
            last_run_timestamp TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
            status VARCHAR(50) DEFAULT 'active',
            created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
        );
        """
        
        # Search Sessions Table
        search_sessions_sql = """
        CREATE TABLE IF NOT EXISTS search_sessions (
            session_id VARCHAR(255) PRIMARY KEY,
            last_query_text TEXT NULL,
            last_query_timestamp TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
            total_results_count INTEGER DEFAULT 0,
            created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
        );
        """
        
        # Session Results Table
        session_results_sql = """
        CREATE TABLE IF NOT EXISTS session_results (
            session_result_id SERIAL PRIMARY KEY,
            session_id VARCHAR(255) NOT NULL,
            frame_pkid INTEGER NOT NULL,
            frame_id VARCHAR(255) NULL,
            confidence_score DOUBLE PRECISION NULL,
            relevance_score DOUBLE PRECISION NULL,
            result_order INTEGER NULL,
            is_active BOOLEAN DEFAULT true,
            created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
        );
        """
        
        # Execute table creation
        tables = [
            (camera_frame_master_sql, "camera_frame_master table"),
            (faces_sql, "faces table"),
            (lpr_sql, "lpr table"),
            (weapons_sql, "weapons table"),
            (objects_sql, "objects table"),
            (processing_status_sql, "processing_status table"),
            (search_sessions_sql, "search_sessions table"),
            (session_results_sql, "session_results table")
        ]
        
        for table_sql, description in tables:
            self.execute_sql(table_sql, f"Created {description}")

    def create_foreign_keys(self):
        """Create foreign key constraints"""
        self.print_info("Creating foreign key constraints...")
        
        foreign_keys = [
            """
            ALTER TABLE camera_frame_master 
            ADD CONSTRAINT IF NOT EXISTS fk_camera_frame_master_faces 
            FOREIGN KEY (faces_fk) REFERENCES faces(pkid) ON DELETE SET NULL;
            """,
            """
            ALTER TABLE camera_frame_master 
            ADD CONSTRAINT IF NOT EXISTS fk_camera_frame_master_weapons 
            FOREIGN KEY (weapons_fk) REFERENCES weapons(pkid) ON DELETE SET NULL;
            """,
            """
            ALTER TABLE camera_frame_master 
            ADD CONSTRAINT IF NOT EXISTS fk_camera_frame_master_lpr 
            FOREIGN KEY (lpr_fk) REFERENCES lpr(pkid) ON DELETE SET NULL;
            """,
            """
            ALTER TABLE camera_frame_master 
            ADD CONSTRAINT IF NOT EXISTS fk_camera_frame_master_objects 
            FOREIGN KEY (objects_fk) REFERENCES objects(pkid) ON DELETE SET NULL;
            """,
            """
            ALTER TABLE session_results 
            ADD CONSTRAINT IF NOT EXISTS fk_session_results_session 
            FOREIGN KEY (session_id) REFERENCES search_sessions(session_id) ON DELETE CASCADE;
            """,
            """
            ALTER TABLE session_results 
            ADD CONSTRAINT IF NOT EXISTS fk_session_results_frame 
            FOREIGN KEY (frame_pkid) REFERENCES camera_frame_master(pkid) ON DELETE CASCADE;
            """
        ]
        
        for i, fk_sql in enumerate(foreign_keys, 1):
            self.execute_sql(fk_sql, f"Created foreign key constraint {i}/6")

    def create_indexes(self):
        """Create performance indexes"""
        self.print_info("Creating performance indexes...")
        
        indexes = [
            # Primary lookup indexes
            "CREATE INDEX IF NOT EXISTS idx_camera_frame_master_frame_id ON camera_frame_master(frame_id);",
            "CREATE INDEX IF NOT EXISTS idx_camera_frame_master_camera_id ON camera_frame_master(camera_id);",
            "CREATE INDEX IF NOT EXISTS idx_camera_frame_master_timestamp ON camera_frame_master(timestamp);",
            
            # Child table frame_id indexes
            "CREATE INDEX IF NOT EXISTS idx_faces_frame_id ON faces(frame_id);",
            "CREATE INDEX IF NOT EXISTS idx_lpr_frame_id ON lpr(frame_id);",
            "CREATE INDEX IF NOT EXISTS idx_weapons_frame_id ON weapons(frame_id);",
            
            # Search and filtering indexes
            "CREATE INDEX IF NOT EXISTS idx_camera_frame_master_caption ON camera_frame_master(caption) WHERE caption IS NOT NULL;",
            "CREATE INDEX IF NOT EXISTS idx_camera_frame_master_embedding ON camera_frame_master(caption_embedding) WHERE caption_embedding IS NOT NULL;",
            
            # Session management indexes
            "CREATE INDEX IF NOT EXISTS idx_search_sessions_session_id ON search_sessions(session_id);",
            "CREATE INDEX IF NOT EXISTS idx_session_results_session_id ON session_results(session_id);",
            "CREATE INDEX IF NOT EXISTS idx_session_results_frame_id ON session_results(frame_id);",
            "CREATE INDEX IF NOT EXISTS idx_session_results_is_active ON session_results(is_active);",
            "CREATE INDEX IF NOT EXISTS idx_session_results_relevance_score ON session_results(relevance_score);",
            
            # Additional performance indexes
            "CREATE INDEX IF NOT EXISTS idx_faces_face_id ON faces(face_id) WHERE face_id IS NOT NULL;",
            "CREATE INDEX IF NOT EXISTS idx_lpr_plate_number ON lpr(plate_number) WHERE plate_number IS NOT NULL;",
            "CREATE INDEX IF NOT EXISTS idx_lpr_status ON lpr(status) WHERE status IS NOT NULL;",
            "CREATE INDEX IF NOT EXISTS idx_weapons_weapon ON weapons(weapon) WHERE weapon IS NOT NULL;",
            
            # Timestamp indexes
            "CREATE INDEX IF NOT EXISTS idx_faces_created_at ON faces(created_at);",
            "CREATE INDEX IF NOT EXISTS idx_lpr_created_at ON lpr(created_at);",
            "CREATE INDEX IF NOT EXISTS idx_weapons_created_at ON weapons(created_at);"
        ]
        
        for i, index_sql in enumerate(indexes, 1):
            self.execute_sql(index_sql, f"Created index {i}/{len(indexes)}")

    def create_triggers(self):
        """Create triggers for automatic timestamps"""
        self.print_info("Creating triggers...")
        
        # Create timestamp update function
        function_sql = """
        CREATE OR REPLACE FUNCTION update_updated_at_column()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at = CURRENT_TIMESTAMP;
            RETURN NEW;
        END;
        $$ language plpgsql;
        """
        
        self.execute_sql(function_sql, "Created timestamp update function")
        
        # Create triggers for all tables
        triggers = [
            "CREATE TRIGGER update_camera_frame_master_updated_at BEFORE UPDATE ON camera_frame_master FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();",
            "CREATE TRIGGER update_faces_updated_at BEFORE UPDATE ON faces FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();",
            "CREATE TRIGGER update_lpr_updated_at BEFORE UPDATE ON lpr FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();",
            "CREATE TRIGGER update_weapons_updated_at BEFORE UPDATE ON weapons FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();",
            "CREATE TRIGGER update_objects_updated_at BEFORE UPDATE ON objects FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();",
            "CREATE TRIGGER update_processing_status_updated_at BEFORE UPDATE ON processing_status FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();",
            "CREATE TRIGGER update_search_sessions_updated_at BEFORE UPDATE ON search_sessions FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();"
        ]
        
        for i, trigger_sql in enumerate(triggers, 1):
            # Use DROP TRIGGER IF EXISTS first to avoid conflicts
            table_name = trigger_sql.split(' ON ')[1].split(' FOR')[0]
            trigger_name = trigger_sql.split('CREATE TRIGGER ')[1].split(' BEFORE')[0]
            drop_sql = f"DROP TRIGGER IF EXISTS {trigger_name} ON {table_name};"
            self.execute_sql(drop_sql)
            self.execute_sql(trigger_sql, f"Created trigger {i}/{len(triggers)}")

    def create_views(self):
        """Create useful views"""
        self.print_info("Creating database views...")
        
        # Complete surveillance record view
        surveillance_complete_view = """
        CREATE OR REPLACE VIEW surveillance_complete AS
        SELECT 
            cfm.pkid,
            cfm.camera_id,
            cfm.frame_id,
            cfm.timestamp,
            cfm.caption,
            cfm.pixtral_analysis,
            cfm.behavior,
            
            -- Face data
            f.face_id,
            f.track_id as face_track_id,
            f.frame_path as face_frame_path,
            f.clip_path as face_clip_path,
            f.conf_interval as face_confidence,
            
            -- LPR data
            l.plate_number,
            l.status as lpr_status,
            l.full_text as plate_full_text,
            l.frame_path as lpr_frame_path,
            l.clip_path as lpr_clip_path,
            l.conf_interval as lpr_confidence,
            
            -- Weapon data
            w.weapon,
            w.frame_path as weapon_frame_path,
            w.clip_path as weapon_clip_path,
            w.conf_interval as weapon_confidence,
            
            cfm.created_at,
            cfm.updated_at
        FROM camera_frame_master cfm
        LEFT JOIN faces f ON cfm.faces_fk = f.pkid
        LEFT JOIN lpr l ON cfm.lpr_fk = l.pkid
        LEFT JOIN weapons w ON cfm.weapons_fk = w.pkid;
        """
        
        # Session summary view
        session_summary_view = """
        CREATE OR REPLACE VIEW session_summary AS
        SELECT 
            ss.session_id,
            ss.last_query_text,
            ss.total_results_count,
            ss.created_at as session_created,
            COUNT(sr.session_result_id) as stored_results,
            COUNT(CASE WHEN sr.is_active THEN 1 END) as active_results,
            MAX(sr.relevance_score) as max_relevance,
            AVG(sr.relevance_score) as avg_relevance
        FROM search_sessions ss
        LEFT JOIN session_results sr ON ss.session_id = sr.session_id
        GROUP BY ss.session_id, ss.last_query_text, ss.total_results_count, ss.created_at;
        """
        
        views = [
            (surveillance_complete_view, "surveillance_complete view"),
            (session_summary_view, "session_summary view")
        ]
        
        for view_sql, description in views:
            self.execute_sql(view_sql, f"Created {description}")

    def insert_initial_data(self):
        """Insert initial data"""
        self.print_info("Inserting initial data...")
        
        initial_data_sql = """
        INSERT INTO processing_status (process_name, status) 
        VALUES 
            ('json_ingestion', 'active'),
            ('pixtral_processing', 'active'),
            ('embedding_generation', 'active')
        ON CONFLICT (process_name) DO NOTHING;
        """
        
        self.execute_sql(initial_data_sql, "Inserted initial processing status records")

    def verify_schema(self):
        """Verify schema creation"""
        self.print_info("Verifying schema creation...")
        
        verification_queries = {
            "tables": """
                SELECT COUNT(*) FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name IN ('camera_frame_master', 'faces', 'lpr', 'weapons', 'objects', 'processing_status', 'search_sessions', 'session_results')
            """,
            "indexes": "SELECT COUNT(*) FROM pg_indexes WHERE schemaname = 'public'",
            "foreign_keys": """
                SELECT COUNT(*) FROM information_schema.table_constraints 
                WHERE constraint_type = 'FOREIGN KEY' AND table_schema = 'public'
            """,
            "triggers": "SELECT COUNT(*) FROM pg_trigger WHERE tgname LIKE 'update_%_updated_at'",
            "views": """
                SELECT COUNT(*) FROM information_schema.views 
                WHERE table_schema = 'public' 
                AND table_name IN ('surveillance_complete', 'session_summary')
            """
        }
        
        results = {}
        try:
            with self.connection.cursor() as cursor:
                for key, query in verification_queries.items():
                    cursor.execute(query)
                    results[key] = cursor.fetchone()[0]
                    
                # Check results
                expected = {
                    "tables": 8,
                    "foreign_keys": 6,
                    "triggers": 7,
                    "views": 2
                }
                
                all_good = True
                for key, expected_count in expected.items():
                    actual_count = results[key]
                    if actual_count >= expected_count:
                        self.print_status(f"{key.capitalize()}: {actual_count}/{expected_count}")
                    else:
                        self.print_warning(f"{key.capitalize()}: {actual_count}/{expected_count} (less than expected)")
                        all_good = False
                
                # Indexes (just report count)
                self.print_status(f"Indexes: {results['indexes']} created")
                
                return all_good
                
        except psycopg2.Error as e:
            self.print_error(f"Schema verification failed: {e}")
            return False

    def create_complete_schema(self, host, port, database, user, password):
        """Create the complete surveillance database schema"""
        self.print_banner()
        
        # Show configuration
        self.print_info("Schema Creation Configuration:")
        print(f"  📍 Host: {host}")
        print(f"  🔌 Port: {port}")
        print(f"  🗄️ Database: {database}")
        print(f"  👤 User: {user}")
        print("")
        
        # Connect to database
        if not self.connect_database(host, port, database, user, password):
            return False
            
        try:
            # Create schema components
            self.create_extensions()
            self.create_main_tables()
            self.create_foreign_keys()
            self.create_indexes()
            self.create_triggers()
            self.create_views()
            self.insert_initial_data()
            
            # Verify creation
            if self.verify_schema():
                self.print_success_message()
                return True
            else:
                self.print_error("Schema verification failed")
                return False
                
        except Exception as e:
            self.print_error(f"Schema creation failed: {e}")
            return False
        finally:
            if self.connection:
                self.connection.close()

    def print_success_message(self):
        """Print success message"""
        print("")
        print(f"{Colors.GREEN}")
        print("🎉 SCHEMA CREATION SUCCESSFUL!")
        print("=" * 30)
        print(f"{Colors.RESET}")
        
        self.print_status("Surveillance database schema is ready for:")
        print("  📥 JSON ingestion with Azure upload")
        print("  🎨 Enhanced Pixtral caption processing")
        print("  🔍 Semantic search with embeddings")
        print("  📋 Session-based progressive filtering")
        print("  🤖 Agent Sam API integration")
        print("  🚀 Production deployment")
        print("")
        
        self.print_info("Next steps:")
        print("  1. Configure your .env file with database credentials")
        print("  2. Start JSON ingestion: python main.py --continuous")
        print("  3. Start Pixtral worker: python pixtral_worker_enhanced.py")
        print("  4. Start Agent API: python agent_api_endpoint_optimized.py")
        print("")
        
        self.print_status("Database schema creation complete!")

def main():
    parser = argparse.ArgumentParser(
        description="Create complete surveillance database schema",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python create_schema_complete.py
  python create_schema_complete.py --host myserver --database mydb
  
Environment Variables:
  POSTGRES_HOST, POSTGRES_PORT, POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_DB
        """
    )
    
    # Command line arguments with environment variable defaults
    parser.add_argument('--host', default=os.getenv('POSTGRES_HOST', 'localhost'),
                       help='Database host (default: localhost)')
    parser.add_argument('--port', type=int, default=int(os.getenv('POSTGRES_PORT', '5432')),
                       help='Database port (default: 5432)')
    parser.add_argument('--database', default=os.getenv('POSTGRES_DB', 'surveillance'),
                       help='Database name (default: surveillance)')
    parser.add_argument('--user', default=os.getenv('POSTGRES_USER', 'aibox_user'),
                       help='Database user (default: aibox_user)')
    parser.add_argument('--password', default=os.getenv('POSTGRES_PASSWORD'),
                       help='Database password (from POSTGRES_PASSWORD env var)')
    
    args = parser.parse_args()
    
    # Validate password
    if not args.password:
        print(f"{Colors.RED}❌ Database password required{Colors.RESET}")
        print("Set POSTGRES_PASSWORD environment variable or use --password")
        print("")
        print("Example:")
        print("  export POSTGRES_PASSWORD='your_password'")
        print("  python create_schema_complete.py")
        sys.exit(1)
    
    # Create schema
    creator = SurveillanceSchemaCreator()
    success = creator.create_complete_schema(
        args.host, args.port, args.database, args.user, args.password
    )
    
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
