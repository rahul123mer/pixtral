#!/usr/bin/env python3
"""
Environment Management Utility for Pixtral Surveillance System

This script helps manage .env configuration and test connectivity.
"""

import os
import sys
from pathlib import Path

def show_env_status():
    """Show current environment variable status."""
    print("🔧 Environment Configuration Status")
    print("=" * 50)
    
    # PostgreSQL Configuration
    postgres_vars = [
        'POSTGRES_HOST',
        'POSTGRES_PORT', 
        'POSTGRES_USER',
        'POSTGRES_PASSWORD',
        'POSTGRES_SURVEILLANCE_DB',
        'POSTGRES_DB',
        'POSTGRES_INGESTOR_DB'
    ]
    
    print("\n📊 PostgreSQL Configuration:")
    for var in postgres_vars:
        value = os.getenv(var)
        if var == 'POSTGRES_PASSWORD':
            display_value = '*' * len(value) if value else 'NOT SET'
        else:
            display_value = value or 'NOT SET'
        status = "✅" if value else "❌"
        print(f"  {status} {var}: {display_value}")
    
    # Pixtral Configuration
    print("\n🤖 Pixtral Configuration:")
    pixtral_vars = [
        'PIXTRAL_API_KEY',
        'PIXTRAL_API_URL',
        'MOCK_PIXTRAL'
    ]
    
    for var in pixtral_vars:
        value = os.getenv(var)
        if var == 'PIXTRAL_API_KEY' and value:
            display_value = f"{value[:10]}..." if len(value) > 10 else '*' * len(value)
        else:
            display_value = value or 'NOT SET'
        status = "✅" if value else ("⚠️" if var in ['PIXTRAL_API_KEY', 'PIXTRAL_API_URL'] else "ℹ️")
        print(f"  {status} {var}: {display_value}")
    
    # System Configuration
    print("\n⚙️ System Configuration:")
    system_vars = [
        'LOG_LEVEL',
        'SYSTEM_ENV',
        'DB_POOL_MAX_CONN',
        'PIXTRAL_BATCH_SIZE'
    ]
    
    for var in system_vars:
        value = os.getenv(var)
        display_value = value or 'DEFAULT'
        status = "✅" if value else "ℹ️"
        print(f"  {status} {var}: {display_value}")

def test_database_connection():
    """Test database connectivity."""
    print("\n🔍 Testing Database Connection...")
    
    try:
        # Load environment
        from dotenv import load_dotenv
        load_dotenv("/Users/ramnareshsingh/ai_box_code/ai-box-prod/.env")
        
        # Test connection
        from postgres_helper import get_surveillance_db
        
        db = get_surveillance_db()
        with db.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT version()")
                version = cur.fetchone()[0]
                print(f"✅ Connected to: {version[:50]}...")
                
                # Test surveillance tables
                cur.execute("""
                    SELECT table_name 
                    FROM information_schema.tables 
                    WHERE table_schema = 'public' 
                    AND table_name IN ('camera_frame_master', 'faces', 'weapons', 'lpr')
                """)
                tables = [row[0] for row in cur.fetchall()]
                print(f"✅ Surveillance tables found: {', '.join(tables)}")
                
        return True
        
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return False

def validate_env_file():
    """Validate .env file exists and has required variables."""
    env_file = Path("/Users/ramnareshsingh/ai_box_code/ai-box-prod/.env")
    
    print("📋 Validating .env file...")
    
    if not env_file.exists():
        print(f"❌ .env file not found at: {env_file}")
        return False
    
    print(f"✅ .env file found at: {env_file}")
    
    # Check required variables
    required_vars = [
        'POSTGRES_HOST',
        'POSTGRES_USER', 
        'POSTGRES_PASSWORD',
        'POSTGRES_SURVEILLANCE_DB'
    ]
    
    missing_vars = []
    with open(env_file, 'r') as f:
        content = f.read()
        
    for var in required_vars:
        if f"{var}=" not in content or f"{var}=\n" in content:
            missing_vars.append(var)
    
    if missing_vars:
        print(f"❌ Missing required variables: {', '.join(missing_vars)}")
        return False
    else:
        print("✅ All required variables present")
        return True

def show_usage_examples():
    """Show usage examples."""
    print("\n📚 Usage Examples:")
    print("=" * 50)
    
    print("\n🚀 Start Services:")
    print("  # Terminal 1 - Polling Service")
    print("  cd /Users/ramnareshsingh/ai_box_code")
    print("  source env/bin/activate")
    print("  cd ai-box-prod/services/pixtral_surveillance")
    print("  python3 main.py")
    print()
    print("  # Terminal 2 - Pixtral Worker")
    print("  cd /Users/ramnareshsingh/ai_box_code")
    print("  source env/bin/activate")
    print("  cd ai-box-prod/services/pixtral_surveillance")
    print("  python3 pixtral_worker.py --continuous")
    
    print("\n🔍 Monitor System:")
    print("  python3 db_setup.py --query        # View database contents")
    print("  python3 db_setup.py --stats        # Database statistics")
    print("  python3 main.py --status           # Polling service status")
    print("  python3 pixtral_worker.py --status # Captioning status")
    
    print("\n🛠️ Maintenance:")
    print("  python3 db_setup.py --reset        # Reset database")
    print("  python3 test_system.py             # Run system tests")

def main():
    """Main function."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Pixtral Surveillance Environment Manager")
    parser.add_argument('--status', action='store_true', help='Show environment status')
    parser.add_argument('--test-db', action='store_true', help='Test database connection')
    parser.add_argument('--validate', action='store_true', help='Validate .env file')
    parser.add_argument('--examples', action='store_true', help='Show usage examples')
    parser.add_argument('--all', action='store_true', help='Run all checks')
    
    args = parser.parse_args()
    
    if args.all or not any(vars(args).values()):
        args.status = True
        args.validate = True
        args.test_db = True
        args.examples = True
    
    print("🎯 Pixtral Surveillance Environment Manager")
    print("=" * 60)
    
    success = True
    
    if args.validate:
        if not validate_env_file():
            success = False
    
    if args.status:
        show_env_status()
    
    if args.test_db:
        if not test_database_connection():
            success = False
    
    if args.examples:
        show_usage_examples()
    
    print("\n" + "=" * 60)
    if success:
        print("🎉 Environment is properly configured!")
    else:
        print("⚠️ Environment configuration issues detected")
    print("=" * 60)

if __name__ == "__main__":
    main()
