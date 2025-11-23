#!/usr/bin/env python3
"""
PostgreSQL setup helper for Pixtral Surveillance System.

This script helps set up the PostgreSQL environment and test the system.
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def check_postgresql_running():
    """Check if PostgreSQL is running."""
    try:
        result = subprocess.run(['pg_isready'], capture_output=True, text=True)
        return result.returncode == 0
    except FileNotFoundError:
        print("❌ PostgreSQL client tools not found. Please install PostgreSQL.")
        return False

def check_python_dependencies():
    """Check if Python dependencies are installed."""
    try:
        import psycopg2
        import yaml
        print("✅ Python dependencies available")
        return True
    except ImportError as e:
        print(f"❌ Missing Python dependency: {e}")
        print("   Run: pip install -r requirements.txt")
        return False

def setup_environment():
    """Help user set up environment variables."""
    print("\n🔧 Setting up PostgreSQL environment...")
    
    # Check if .env file exists
    env_file = Path(".env")
    template_file = Path("ENV_TEMPLATE.txt")
    
    if env_file.exists():
        print(f"✅ Found existing .env file: {env_file}")
        return True
    
    if not template_file.exists():
        print(f"❌ Template file not found: {template_file}")
        return False
    
    # Ask user if they want to copy template
    response = input(f"📋 Copy {template_file} to .env? (y/N): ").strip().lower()
    
    if response == 'y':
        try:
            shutil.copy(template_file, env_file)
            print(f"✅ Created .env file from template")
            print(f"📝 Please edit .env file and set your PostgreSQL password")
            print(f"   Required: POSTGRES_PASSWORD=your_password")
            return True
        except Exception as e:
            print(f"❌ Error creating .env file: {e}")
            return False
    else:
        print("💡 To set up manually, export these environment variables:")
        print("   export POSTGRES_PASSWORD=your_password")
        print("   export POSTGRES_HOST=localhost")
        print("   export POSTGRES_USER=aibox_user")
        print("   export POSTGRES_SURVEILLANCE_DB=surveillance")
        return False

def test_database_connection():
    """Test database connection."""
    print("\n🔍 Testing database connection...")
    
    # Check if password is set
    if not os.getenv('POSTGRES_PASSWORD'):
        print("❌ POSTGRES_PASSWORD environment variable not set")
        return False
    
    try:
        from postgres_helper import get_surveillance_db
        
        db = get_surveillance_db()
        with db.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT version()")
                version = cur.fetchone()[0]
                print(f"✅ Connected to PostgreSQL: {version}")
                return True
                
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        print("\n🛠️  Troubleshooting:")
        print("   1. Ensure PostgreSQL is running")
        print("   2. Check POSTGRES_PASSWORD is correct") 
        print("   3. Verify user 'aibox_user' exists and has permissions")
        print("   4. Database 'surveillance' should be created automatically")
        return False

def run_database_setup():
    """Run database setup."""
    print("\n🗄️ Setting up surveillance database...")
    
    try:
        from db_setup import setup_database
        
        db = setup_database()
        print("✅ Database setup completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Database setup failed: {e}")
        return False

def run_system_test():
    """Run system test."""
    print("\n🧪 Running system test...")
    
    try:
        from test_system import run_complete_system_test
        
        success = run_complete_system_test()
        if success:
            print("✅ System test passed!")
        else:
            print("❌ System test failed!")
        return success
        
    except Exception as e:
        print(f"❌ System test error: {e}")
        return False

def main():
    """Main setup function."""
    print("=" * 60)
    print("🚀 Pixtral Surveillance PostgreSQL Setup")
    print("=" * 60)
    
    # Step 1: Check PostgreSQL
    print("\n1️⃣ Checking PostgreSQL...")
    if not check_postgresql_running():
        print("❌ PostgreSQL is not running. Please start PostgreSQL first.")
        sys.exit(1)
    print("✅ PostgreSQL is running")
    
    # Step 2: Check Python dependencies
    print("\n2️⃣ Checking Python dependencies...")
    if not check_python_dependencies():
        sys.exit(1)
    
    # Step 3: Setup environment
    print("\n3️⃣ Setting up environment...")
    setup_environment()
    
    # Ask user what they want to do
    print("\n" + "=" * 60)
    print("🎯 What would you like to do?")
    print("  1. Test database connection only")
    print("  2. Setup database schema")
    print("  3. Run complete system test")
    print("  4. All of the above")
    
    choice = input("\nEnter choice (1-4): ").strip()
    
    if choice in ['1', '4']:
        if not test_database_connection():
            print("\n❌ Cannot proceed without database connection")
            sys.exit(1)
    
    if choice in ['2', '4']:
        if not run_database_setup():
            print("\n❌ Database setup failed")
            sys.exit(1)
    
    if choice in ['3', '4']:
        if not run_system_test():
            print("\n❌ System test failed")
            sys.exit(1)
    
    print("\n" + "=" * 60)
    print("🎉 Setup completed successfully!")
    print("=" * 60)
    
    print("\n📚 Next steps:")
    print("  1. Update config.yaml with your actual data folder paths")
    print("  2. Start the polling service: python3 main.py")
    print("  3. Start the Pixtral worker: python3 pixtral_worker.py --continuous")
    print("  4. Check logs for any issues")
    
    print("\n💡 Useful commands:")
    print("  python3 db_setup.py --query     # View database contents")
    print("  python3 db_setup.py --stats     # Show database statistics")
    print("  python3 main.py --status        # Check polling status")
    print("  python3 pixtral_worker.py --status  # Check captioning status")

if __name__ == "__main__":
    main()
