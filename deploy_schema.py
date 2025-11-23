#!/usr/bin/env python3
"""
Surveillance Database Schema Deployment Script (Python Version)

This script deploys the complete surveillance database schema to PostgreSQL.
Alternative to the bash script for cross-platform compatibility.

Usage:
    python deploy_schema.py
    python deploy_schema.py --host myserver --database mydb --user myuser
"""

import argparse
import os
import sys
import subprocess
from datetime import datetime
from pathlib import Path

class Colors:
    """ANSI color codes for terminal output"""
    RED = '\033[0;31m'
    GREEN = '\033[0;32m'
    YELLOW = '\033[1;33m'
    BLUE = '\033[0;34m'
    RESET = '\033[0m'

class SchemaDeployer:
    def __init__(self):
        self.schema_file = "create_complete_schema.sql"
        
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
        print("=" * 55)
        print("   SURVEILLANCE DATABASE SCHEMA DEPLOYMENT")
        print("=" * 55)
        print(f"{Colors.RESET}")
        
    def validate_prerequisites(self):
        """Validate that all prerequisites are met"""
        self.print_info("Validating deployment prerequisites...")
        
        # Check if schema file exists
        if not Path(self.schema_file).exists():
            self.print_error(f"Schema file not found: {self.schema_file}")
            self.print_info("Make sure you're running this script from the directory containing the schema file")
            return False
            
        # Check if psql is available
        try:
            subprocess.run(['psql', '--version'], capture_output=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            self.print_error("psql command not found")
            self.print_info("Please install PostgreSQL client tools")
            return False
            
        self.print_status("All prerequisites satisfied")
        return True
        
    def test_connection(self, host, port, database, user):
        """Test database connection"""
        self.print_info("Testing database connection...")
        
        try:
            cmd = [
                'psql', 
                '-h', host,
                '-p', str(port),
                '-U', user,
                '-d', database,
                '-c', 'SELECT version();'
            ]
            
            result = subprocess.run(cmd, capture_output=True, check=True, text=True)
            self.print_status("Database connection successful")
            return True
            
        except subprocess.CalledProcessError as e:
            self.print_error("Cannot connect to database")
            self.print_info("Please check:")
            print("  • Database server is running")
            print("  • Connection parameters are correct") 
            print("  • User has proper permissions")
            print("  • PGPASSWORD environment variable is set (if needed)")
            print("")
            print("Example:")
            print("  export PGPASSWORD='your_password'")
            print("  python deploy_schema.py")
            return False
            
    def create_backup(self, host, port, database, user):
        """Create backup of existing schema"""
        self.print_info("Creating backup of existing schema...")
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = f"schema_backup_{timestamp}.sql"
        
        try:
            cmd = [
                'pg_dump',
                '-h', host,
                '-p', str(port), 
                '-U', user,
                '-d', database,
                '--schema-only'
            ]
            
            with open(backup_file, 'w') as f:
                subprocess.run(cmd, stdout=f, check=True)
                
            self.print_status(f"Schema backup created: {backup_file}")
            return backup_file
            
        except subprocess.CalledProcessError:
            self.print_warning("Could not create schema backup (normal for empty databases)")
            return None
            
    def deploy_schema(self, host, port, database, user):
        """Deploy the schema to the database"""
        self.print_info("Deploying surveillance database schema...")
        
        try:
            cmd = [
                'psql',
                '-h', host,
                '-p', str(port),
                '-U', user, 
                '-d', database,
                '-f', self.schema_file
            ]
            
            result = subprocess.run(cmd, check=True, capture_output=True, text=True)
            self.print_status("Schema deployment completed successfully!")
            return True
            
        except subprocess.CalledProcessError as e:
            self.print_error("Schema deployment failed")
            if e.stderr:
                print(f"Error details: {e.stderr}")
            return False
            
    def verify_deployment(self, host, port, database, user):
        """Verify the schema deployment"""
        self.print_info("Verifying schema deployment...")
        
        verification_query = """
        SELECT 
            COUNT(CASE WHEN table_name IN ('camera_frame_master', 'faces', 'lpr', 'weapons', 'objects', 'processing_status', 'search_sessions', 'session_results') THEN 1 END) as tables_created,
            (SELECT COUNT(*) FROM pg_indexes WHERE schemaname = 'public') as indexes_created,
            (SELECT COUNT(*) FROM information_schema.table_constraints WHERE constraint_type = 'FOREIGN KEY' AND table_schema = 'public') as foreign_keys_created
        FROM information_schema.tables 
        WHERE table_schema = 'public';
        """
        
        try:
            cmd = [
                'psql',
                '-h', host,
                '-p', str(port),
                '-U', user,
                '-d', database,
                '-t',  # tuples only
                '-c', verification_query
            ]
            
            result = subprocess.run(cmd, capture_output=True, check=True, text=True)
            output = result.stdout.strip()
            
            # Parse the result
            parts = [part.strip() for part in output.split('|')]
            
            if len(parts) >= 3:
                tables = int(parts[0])
                indexes = int(parts[1])
                foreign_keys = int(parts[2])
                
                if tables == 8:
                    self.print_status("Schema verification passed!")
                    
                    print("")
                    self.print_info("Deployment Summary:")
                    print(f"  📊 Tables: {tables}/8")
                    print(f"  🚀 Indexes: {indexes}")
                    print(f"  🔗 Foreign Keys: {foreign_keys}")
                    
                    return True
                else:
                    self.print_error(f"Expected 8 tables, found {tables}")
                    return False
            else:
                self.print_error("Unexpected verification result format")
                return False
                
        except subprocess.CalledProcessError as e:
            self.print_error("Schema verification failed")
            return False
            
    def show_success_message(self):
        """Show final success message"""
        print("")
        print(f"{Colors.GREEN}")
        print("🎉 DEPLOYMENT SUCCESSFUL!")
        print("=" * 25)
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
        print("  1. Configure your application's database connection")
        print("  2. Start the JSON ingestion service (main.py)")
        print("  3. Start the Pixtral worker (pixtral_worker_enhanced.py)")
        print("  4. Start the Agent API (agent_api_endpoint_optimized.py)")
        print("")
        
        self.print_status("Database deployment complete!")
        
    def deploy(self, host, port, database, user):
        """Main deployment function"""
        self.print_banner()
        
        # Validate prerequisites
        if not self.validate_prerequisites():
            return False
            
        # Show configuration
        print("")
        self.print_info("Deployment Configuration:")
        print(f"  📍 Host: {host}")
        print(f"  🔌 Port: {port}")
        print(f"  🗄️ Database: {database}")
        print(f"  👤 User: {user}")
        print(f"  📄 Schema File: {self.schema_file}")
        print("")
        
        # Ask for confirmation
        try:
            response = input("🤔 Proceed with schema deployment? (y/N): ").strip().lower()
            if response not in ['y', 'yes']:
                self.print_warning("Deployment cancelled by user")
                return False
        except KeyboardInterrupt:
            print("")
            self.print_warning("Deployment cancelled by user")
            return False
            
        # Execute deployment steps
        if not self.test_connection(host, port, database, user):
            return False
            
        self.create_backup(host, port, database, user)
        
        if not self.deploy_schema(host, port, database, user):
            return False
            
        if not self.verify_deployment(host, port, database, user):
            return False
            
        self.show_success_message()
        return True

def main():
    parser = argparse.ArgumentParser(
        description="Deploy surveillance database schema to PostgreSQL",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python deploy_schema.py                                # Use defaults
  python deploy_schema.py --host myserver --database mydb --user myuser
  python deploy_schema.py --host prod.db.com --port 5433
        """
    )
    
    parser.add_argument('--host', '-h', default='localhost',
                       help='Database host (default: localhost)')
    parser.add_argument('--port', '-p', type=int, default=5432,
                       help='Database port (default: 5432)')
    parser.add_argument('--database', '-d', default='surveillance',
                       help='Database name (default: surveillance)')
    parser.add_argument('--user', '-u', default='aibox_user',
                       help='Database user (default: aibox_user)')
    
    args = parser.parse_args()
    
    deployer = SchemaDeployer()
    success = deployer.deploy(args.host, args.port, args.database, args.user)
    
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
