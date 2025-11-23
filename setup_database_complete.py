#!/usr/bin/env python3
"""
Complete PostgreSQL Database Setup Script for Pixtral Surveillance System

This script uses configuration from the root .env file and existing schema files
to set up the complete PostgreSQL database for the surveillance system.

Usage:
    python3 setup_database_complete.py --install     # Install PostgreSQL and setup
    python3 setup_database_complete.py --setup-only  # Setup database only (if PostgreSQL already installed)
    python3 setup_database_complete.py --test        # Test database connection
    python3 setup_database_complete.py --status      # Show database status

Configuration is read from the root .env file:
    - POSTGRES_HOST=localhost
    - POSTGRES_PORT=5432
    - POSTGRES_USER=aibox_user
    - POSTGRES_PASSWORD=root
    - POSTGRES_SURVEILLANCE_DB=surveillance
"""

import os
import sys
import subprocess
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from pathlib import Path
import argparse
from typing import Optional

# Configuration from root .env file
POSTGRES_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'user': 'aibox_user',
    'password': 'root',
    'database': 'surveillance'
}

def print_header(title: str):
    """Print a formatted header."""
    print("=" * 80)
    print(f"🎯 {title}")
    print("=" * 80)

def print_step(step: str):
    """Print a step indicator."""
    print(f"\n📍 {step}")
    print("-" * 50)

def run_command(cmd: str, check: bool = True, capture: bool = False) -> Optional[str]:
    """Run a shell command."""
    try:
        if capture:
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, check=check)
            return result.stdout.strip()
        else:
            result = subprocess.run(cmd, shell=True, check=check)
            return None
    except subprocess.CalledProcessError as e:
        if check:
            print(f"❌ Command failed: {cmd}")
            print(f"Error: {e}")
            return None
        return None

def check_postgres_installed() -> bool:
    """Check if PostgreSQL is installed."""
    print_step("Checking PostgreSQL Installation")
    
    # Check if psql is available
    psql_path = run_command("which psql", check=False, capture=True)
    if not psql_path:
        print("❌ PostgreSQL client (psql) not found")
        return False
    
    print(f"✅ PostgreSQL client found at: {psql_path}")
    
    # Check if service exists
    service_status = run_command("systemctl is-active postgresql", check=False, capture=True)
    if service_status:
        print(f"✅ PostgreSQL service status: {service_status}")
        return True
    else:
        print("⚠️  PostgreSQL service not found or not active")
        return False

def install_postgresql():
    """Install PostgreSQL and required extensions."""
    print_step("Installing PostgreSQL")
    
    print("📦 Updating package list...")
    run_command("sudo apt update")
    
    print("📦 Installing PostgreSQL packages...")
    run_command("sudo apt install -y postgresql postgresql-contrib postgresql-client-common")
    
    print("📦 Installing pgvector extension...")
    run_command("sudo apt install -y postgresql-14-pgvector", check=False)
    
    print("🔄 Starting PostgreSQL service...")
    run_command("sudo systemctl start postgresql")
    run_command("sudo systemctl enable postgresql")
    
    print("✅ PostgreSQL installation completed!")

def setup_database_user():
    """Create the aibox_user and surveillance database."""
    print_step("Setting up Database User and Database")
    
    # Create SQL commands
    create_user_sql = f"""
    DO $$
    BEGIN
        IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = '{POSTGRES_CONFIG['user']}') THEN
            CREATE USER {POSTGRES_CONFIG['user']} WITH PASSWORD '{POSTGRES_CONFIG['password']}';
        END IF;
    END
    $$;
    """
    
    create_db_sql = f"""
    SELECT 'CREATE DATABASE {POSTGRES_CONFIG['database']} OWNER {POSTGRES_CONFIG['user']};'
    WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = '{POSTGRES_CONFIG['database']}')\\gexec
    """
    
    grant_permissions_sql = f"""
    GRANT ALL PRIVILEGES ON DATABASE {POSTGRES_CONFIG['database']} TO {POSTGRES_CONFIG['user']};
    ALTER USER {POSTGRES_CONFIG['user']} CREATEDB;
    """
    
    try:
        print("🔐 Creating database user and database...")
        
        # Connect as postgres superuser to create user and database
        conn = psycopg2.connect(
            host="localhost",
            port=5432,
            user="postgres",
            database="postgres"
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cur = conn.cursor()
        
        # Create user
        print(f"👤 Creating user: {POSTGRES_CONFIG['user']}")
        cur.execute(create_user_sql)
        
        # Create database
        print(f"🗄️ Creating database: {POSTGRES_CONFIG['database']}")
        cur.execute(create_db_sql)
        
        # Grant permissions
        print("🔑 Granting permissions...")
        cur.execute(grant_permissions_sql)
        
        cur.close()
        conn.close()
        
        print("✅ Database user and database created successfully!")
        
    except Exception as e:
        print(f"❌ Failed to create user/database: {e}")
        print("💡 You may need to run this with different privileges or manually create the user")
        return False
    
    return True

def load_database_schema():
    """Load the database schema from existing schema files."""
    print_step("Loading Database Schema")
    
    # Check for schema files
    schema_files = [
        "schema_surveillance_postgres.sql",
        "schema_surveillance_postgres_simple.sql"
    ]
    
    schema_file = None
    for file in schema_files:
        if os.path.exists(file):
            schema_file = file
            break
    
    if not schema_file:
        print("❌ No schema file found!")
        print(f"Looking for: {schema_files}")
        return False
    
    print(f"📄 Using schema file: {schema_file}")
    
    try:
        # Connect to surveillance database
        conn = psycopg2.connect(
            host=POSTGRES_CONFIG['host'],
            port=POSTGRES_CONFIG['port'],
            user=POSTGRES_CONFIG['user'],
            password=POSTGRES_CONFIG['password'],
            database=POSTGRES_CONFIG['database']
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cur = conn.cursor()
        
        # Read and execute schema file
        with open(schema_file, 'r') as f:
            schema_sql = f.read()
        
        print("🔨 Creating database tables and indexes...")
        cur.execute(schema_sql)
        
        cur.close()
        conn.close()
        
        print("✅ Database schema loaded successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Failed to load schema: {e}")
        return False

def test_database_connection():
    """Test database connection and show status."""
    print_step("Testing Database Connection")
    
    try:
        # Test connection
        conn = psycopg2.connect(
            host=POSTGRES_CONFIG['host'],
            port=POSTGRES_CONFIG['port'],
            user=POSTGRES_CONFIG['user'],
            password=POSTGRES_CONFIG['password'],
            database=POSTGRES_CONFIG['database']
        )
        cur = conn.cursor()
        
        # Test basic query
        cur.execute("SELECT version();")
        version = cur.fetchone()[0]
        print(f"✅ PostgreSQL Version: {version}")
        
        # Check tables
        cur.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public' 
            ORDER BY table_name;
        """)
        tables = cur.fetchall()
        
        if tables:
            print(f"✅ Database tables ({len(tables)}):")
            for table in tables:
                print(f"   - {table[0]}")
        else:
            print("⚠️  No tables found in database")
        
        # Check extensions
        cur.execute("SELECT extname FROM pg_extension ORDER BY extname;")
        extensions = cur.fetchall()
        
        if extensions:
            print(f"✅ PostgreSQL extensions ({len(extensions)}):")
            for ext in extensions:
                print(f"   - {ext[0]}")
        
        cur.close()
        conn.close()
        
        print("\n🎉 Database connection test successful!")
        return True
        
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        print("\n🔧 Troubleshooting tips:")
        print("   1. Ensure PostgreSQL service is running: sudo systemctl start postgresql")
        print("   2. Check if user exists: sudo -u postgres psql -c '\\du'")
        print(f"   3. Check if database exists: sudo -u postgres psql -c '\\l'")
        print("   4. Verify password is correct in root .env file")
        return False

def show_database_status():
    """Show comprehensive database status."""
    print_step("Database Status Summary")
    
    print(f"📊 Configuration (from root .env):")
    print(f"   Host: {POSTGRES_CONFIG['host']}")
    print(f"   Port: {POSTGRES_CONFIG['port']}")
    print(f"   User: {POSTGRES_CONFIG['user']}")
    print(f"   Database: {POSTGRES_CONFIG['database']}")
    
    # PostgreSQL service status
    service_status = run_command("systemctl is-active postgresql", check=False, capture=True)
    if service_status == "active":
        print("✅ PostgreSQL service: Running")
    else:
        print(f"❌ PostgreSQL service: {service_status or 'Not running'}")
    
    # Test connection
    test_database_connection()

def main():
    """Main function."""
    parser = argparse.ArgumentParser(description="PostgreSQL Setup for Pixtral Surveillance System")
    parser.add_argument("--install", action="store_true", help="Install PostgreSQL and setup database")
    parser.add_argument("--setup-only", action="store_true", help="Setup database only (PostgreSQL already installed)")
    parser.add_argument("--test", action="store_true", help="Test database connection")
    parser.add_argument("--status", action="store_true", help="Show database status")
    
    args = parser.parse_args()
    
    # If no arguments, show help
    if not any(vars(args).values()):
        print_header("Pixtral Surveillance PostgreSQL Setup")
        parser.print_help()
        print("\n💡 Recommended workflow:")
        print("   1. python3 setup_database_complete.py --install")
        print("   2. python3 setup_database_complete.py --test")
        return
    
    print_header("Pixtral Surveillance PostgreSQL Setup")
    print(f"📁 Working directory: {os.getcwd()}")
    print(f"🔧 Using configuration from root .env file")
    
    success = True
    
    if args.install:
        print_header("FULL INSTALLATION MODE")
        
        if not check_postgres_installed():
            install_postgresql()
        
        if not setup_database_user():
            success = False
        
        if success and not load_database_schema():
            success = False
        
        if success:
            test_database_connection()
    
    elif args.setup_only:
        print_header("DATABASE SETUP ONLY MODE")
        
        if not check_postgres_installed():
            print("❌ PostgreSQL not installed. Use --install flag first.")
            success = False
        else:
            if not setup_database_user():
                success = False
            
            if success and not load_database_schema():
                success = False
            
            if success:
                test_database_connection()
    
    elif args.test:
        print_header("CONNECTION TEST MODE")
        success = test_database_connection()
    
    elif args.status:
        print_header("DATABASE STATUS MODE")
        show_database_status()
    
    # Final summary
    print("\n" + "=" * 80)
    if success:
        print("🎉 PostgreSQL setup completed successfully!")
        print("\n📋 Next steps:")
        print("   1. Test the pixtral surveillance system: python3 db_setup.py --stats")
        print("   2. Start the polling service: python3 main.py")
        print("   3. Start the Pixtral worker: python3 pixtral_worker.py --continuous")
    else:
        print("❌ PostgreSQL setup encountered errors")
        print("\n🔧 Please check the error messages above and retry")
    print("=" * 80)

if __name__ == "__main__":
    main()
