#!/bin/bash
# 🚀 LOCAL SETUP SCRIPT - Based on Real Issues We Solved
# Automates the complete local setup process

set -e  # Exit on error

echo "🚀 PIXTRAL SURVEILLANCE - LOCAL SETUP"
echo "======================================"
echo ""
echo "📋 This script addresses all issues we encountered:"
echo "• PostgreSQL installation and configuration"
echo "• Python virtual environment setup"
echo "• Database schema creation with fixes"
echo "• All missing columns and dependencies"
echo ""

# Function to check command success
check_success() {
    if [ $? -eq 0 ]; then
        echo "✅ $1"
    else
        echo "❌ $1 FAILED"
        read -p "Continue anyway? (y/N): " choice
        if [[ ! "$choice" =~ ^[Yy]$ ]]; then
            exit 1
        fi
    fi
}

# Check if running as root
if [ "$EUID" -eq 0 ]; then
    echo "❌ Please run as regular user (not root)"
    echo "   The script will use sudo when needed"
    exit 1
fi

# Step 1: System preparation
echo "1️⃣ Updating system packages..."
sudo apt update && sudo apt upgrade -y
check_success "System updated"

echo "2️⃣ Installing essential tools..."
sudo apt install -y git wget curl build-essential python3-pip python3-venv
check_success "Essential tools installed"

# Step 2: PostgreSQL installation
echo "3️⃣ Installing PostgreSQL..."
sudo apt install -y postgresql postgresql-contrib postgresql-client-common
check_success "PostgreSQL installed"

echo "4️⃣ Starting PostgreSQL service..."
sudo systemctl start postgresql
sudo systemctl enable postgresql
check_success "PostgreSQL service started"

# Step 3: Database setup
echo "5️⃣ Creating database user and database..."
echo "   Creating user 'aibox_user' with password 'root'"
sudo -u postgres psql -c "DROP USER IF EXISTS aibox_user;" 2>/dev/null || true
sudo -u postgres psql -c "CREATE USER aibox_user WITH PASSWORD 'root';"
check_success "Database user created"

sudo -u postgres psql -c "DROP DATABASE IF EXISTS surveillance;" 2>/dev/null || true
sudo -u postgres psql -c "CREATE DATABASE surveillance OWNER aibox_user;"
check_success "Database created"

sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE surveillance TO aibox_user;"
sudo -u postgres psql -c "ALTER USER aibox_user CREATEDB;"
check_success "Database privileges granted"

# Step 4: Python environment setup
echo "6️⃣ Setting up Python virtual environment..."
python3 -m venv venv
source venv/bin/activate
check_success "Virtual environment created"

echo "7️⃣ Installing Python dependencies..."
pip install --upgrade pip

# Core dependencies (addressing psycopg2 issue)
pip install psycopg2-binary PyYAML python-dateutil requests python-dotenv
check_success "Core dependencies installed"

# Web framework dependencies
pip install Flask Flask-CORS
check_success "Web framework dependencies installed"

# AI/ML dependencies  
pip install sentence-transformers numpy scikit-learn
check_success "AI/ML dependencies installed"

# Image processing dependencies
pip install Pillow opencv-python
check_success "Image processing dependencies installed"

# Optional VLLM (will work in mock mode)
echo "8️⃣ Installing VLLM (optional - will use mock mode without GPU)..."
pip install vllm torch transformers accelerate sentencepiece 2>/dev/null || echo "⚠️  VLLM installation failed - will use mock mode"

# Step 5: Database schema setup
echo "9️⃣ Loading database schema..."
if [ -f "schema_surveillance_postgres_simple.sql" ]; then
    PGPASSWORD=root psql -h localhost -U aibox_user -d surveillance -f schema_surveillance_postgres_simple.sql
    check_success "Database schema loaded"
else
    echo "❌ Schema file not found: schema_surveillance_postgres_simple.sql"
    echo "   Please ensure you're in the correct directory"
    exit 1
fi

# Step 6: Apply schema fixes (addressing column issues we encountered)
echo "🔟 Applying schema fixes for compatibility..."
PGPASSWORD=root psql -h localhost -U aibox_user -d surveillance -c "
-- Add all missing columns we discovered during setup
ALTER TABLE faces ADD COLUMN IF NOT EXISTS frame_id VARCHAR(255);
ALTER TABLE faces ADD COLUMN IF NOT EXISTS conf_interval DECIMAL(5,2);
ALTER TABLE lpr ADD COLUMN IF NOT EXISTS stopwords TEXT;
ALTER TABLE lpr ADD COLUMN IF NOT EXISTS frame_id VARCHAR(255);
ALTER TABLE lpr ADD COLUMN IF NOT EXISTS conf_interval DECIMAL(5,2);
ALTER TABLE weapons ADD COLUMN IF NOT EXISTS frame_id VARCHAR(255);
ALTER TABLE weapons ADD COLUMN IF NOT EXISTS conf_interval DECIMAL(5,2);

SELECT 'All schema compatibility fixes applied!' as status;
"
check_success "Schema compatibility fixes applied"

# Step 7: Verification
echo "1️⃣1️⃣ Testing system components..."

# Test database connection
echo "Testing database connection..."
PGPASSWORD=root psql -h localhost -U aibox_user -d surveillance -c "SELECT COUNT(*) FROM camera_frame_master;" > /dev/null
check_success "Database connection test"

# Test Python imports
echo "Testing Python imports..."
python3 -c "
import psycopg2
import yaml  
import flask
from sentence_transformers import SentenceTransformer
print('✅ All Python imports working')
"
check_success "Python imports test"

# Test system components
echo "Testing surveillance system initialization..."
python3 -c "
import sys
sys.path.append('.')
try:
    from postgres_helper import get_surveillance_db
    db = get_surveillance_db()
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute('SELECT COUNT(*) FROM camera_frame_master')
            count = cur.fetchone()[0]
    print(f'✅ System test passed: {count} master records')
except Exception as e:
    print(f'❌ System test failed: {e}')
    exit(1)
"
check_success "System initialization test"

echo ""
echo "🎉 LOCAL SETUP COMPLETE!"
echo "========================"
echo ""
echo "✅ WHAT'S BEEN SET UP:"
echo "• PostgreSQL: Installed and configured"
echo "• Database: 'surveillance' with user 'aibox_user'"
echo "• Python: Virtual environment with all dependencies" 
echo "• Schema: Database tables with compatibility fixes"
echo "• Dependencies: All issues we encountered are resolved"
echo ""
echo "🚀 READY TO START SERVICES:"
echo "=========================="
echo ""
echo "Terminal 1 - JSON Ingestion:"
echo "cd $(pwd)"
echo "source venv/bin/activate"  
echo "python3 main.py"
echo ""
echo "Terminal 2 - Pixtral Captioning (Mock Mode):"
echo "cd $(pwd)"
echo "source venv/bin/activate"
echo "python3 pixtral_worker_real_single_frame.py --continuous"
echo ""
echo "Terminal 3 - Agent API:"
echo "cd $(pwd)" 
echo "source venv/bin/activate"
echo "python3 agent_api_endpoint_optimized.py"
echo ""
echo "📊 EXPECTED BEHAVIOR:"
echo "• Terminal 1: Processes JSON files from data/ folders"
echo "• Terminal 2: Shows 'Enhanced Mock' mode, runs every 60s"  
echo "• Terminal 3: API server on http://localhost:5001"
echo ""
echo "🧪 TEST YOUR SETUP:"
echo "curl http://localhost:5001/health"
echo ""
echo "💡 FOR GPU ACCELERATION:"
echo "See NVIDIA_COMPLETE_DEPLOYMENT_GUIDE.md for real Pixtral mode"
echo ""
echo "🏆 Your surveillance system is ready for testing!"
