# 🚀 **COMPLETE LOCAL SETUP GUIDE - BASED ON REAL ISSUES WE SOLVED**

## **📋 STEP-BY-STEP DATABASE TO END-TO-END TESTING**

*This guide includes solutions to ALL issues encountered during our actual setup session*

---

## **🎯 ISSUES WE SOLVED & THEIR SOLUTIONS**

### **Common Issues Encountered:**
1. ❌ PostgreSQL not installed → ✅ Installation + service setup
2. ❌ `psycopg2` import error → ✅ Install `psycopg2-binary`  
3. ❌ Database authentication failed → ✅ Create proper user/database
4. ❌ Missing database columns → ✅ Schema fixes for compatibility
5. ❌ `--continuous` flag unknown → ✅ Correct command usage
6. ❌ Pixtral falls back to mock → ✅ Expected behavior (GPU drivers)
7. ❌ Vector extension missing → ✅ Use simple schema
8. ❌ Virtual environment issues → ✅ Proper venv setup

---

## **📦 STEP 1: SYSTEM PREPARATION**

### **1.1 Check System Requirements:**
```bash
# Check OS version
lsb_release -a

# Check Python version (need 3.8+)
python3 --version

# Check available space (need 10GB+)
df -h
```

### **1.2 Update System:**
```bash
sudo apt update && sudo apt upgrade -y
```

### **1.3 Install Essential Tools:**
```bash
sudo apt install -y git wget curl build-essential python3-pip python3-venv
```

---

## **🗄️ STEP 2: POSTGRESQL INSTALLATION & SETUP**

### **2.1 Install PostgreSQL (Issue we faced: Not installed):**
```bash
# Install PostgreSQL
sudo apt update
sudo apt install -y postgresql postgresql-contrib postgresql-client-common

# Start and enable service
sudo systemctl start postgresql
sudo systemctl enable postgresql

# Verify installation
sudo systemctl status postgresql
```

### **2.2 Create Database User (Issue: Authentication failed):**
```bash
# Create user with password 'root'
sudo -u postgres createuser -P aibox_user
# When prompted, enter: root

# Create database
sudo -u postgres createdb surveillance -O aibox_user

# Grant privileges
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE surveillance TO aibox_user;"
sudo -u postgres psql -c "ALTER USER aibox_user CREATEDB;"
```

### **2.3 Test Database Connection:**
```bash
# Test connection (password: root)
PGPASSWORD=root psql -h localhost -U aibox_user -d surveillance -c "SELECT version();"

# Should show PostgreSQL version
```

---

## **🐍 STEP 3: PYTHON ENVIRONMENT SETUP**

### **3.1 Navigate to Project Directory:**
```bash
cd /path/to/your/pixtral_surveillance
```

### **3.2 Create Virtual Environment:**
```bash
# Create venv
python3 -m venv venv

# Activate venv
source venv/bin/activate

# Verify activation
which python3
# Should show: .../venv/bin/python3
```

### **3.3 Install Core Dependencies (Issue: psycopg2 import error):**
```bash
# Install database driver (CRITICAL - use binary version)
pip install psycopg2-binary

# Install configuration and utilities
pip install PyYAML python-dateutil requests python-dotenv

# Install web framework
pip install Flask Flask-CORS

# Install AI/ML libraries
pip install sentence-transformers numpy scikit-learn

# Install image processing
pip install Pillow opencv-python

# Verify psycopg2 installation
python3 -c "import psycopg2; print('✅ psycopg2 working')"
```

### **3.4 Install Optional VLLM (for real Pixtral - will fail gracefully without GPU):**
```bash
# Install VLLM (will work in mock mode without GPU)
pip install vllm torch transformers accelerate sentencepiece
```

---

## **📊 STEP 4: DATABASE SCHEMA CREATION**

### **4.1 Load Basic Schema (Issue: Vector extension missing):**
```bash
# Use simple schema (no vector dependencies)
source venv/bin/activate
PGPASSWORD=root psql -h localhost -U aibox_user -d surveillance -f schema_surveillance_postgres_simple.sql

# Check for errors - some notices are normal
```

### **4.2 Add Missing Columns (Issue: Schema compatibility):**
```bash
# Add all columns we discovered were missing
PGPASSWORD=root psql -h localhost -U aibox_user -d surveillance -c "
-- Face table fixes
ALTER TABLE faces ADD COLUMN IF NOT EXISTS frame_id VARCHAR(255);
ALTER TABLE faces ADD COLUMN IF NOT EXISTS conf_interval DECIMAL(5,2);

-- LPR table fixes  
ALTER TABLE lpr ADD COLUMN IF NOT EXISTS stopwords TEXT;
ALTER TABLE lpr ADD COLUMN IF NOT EXISTS frame_id VARCHAR(255);
ALTER TABLE lpr ADD COLUMN IF NOT EXISTS conf_interval DECIMAL(5,2);

-- Weapons table fixes
ALTER TABLE weapons ADD COLUMN IF NOT EXISTS frame_id VARCHAR(255);
ALTER TABLE weapons ADD COLUMN IF NOT EXISTS conf_interval DECIMAL(5,2);

SELECT 'All schema fixes applied successfully!' as status;
"
```

### **4.3 Verify Database Schema:**
```bash
# Check tables were created
PGPASSWORD=root psql -h localhost -U aibox_user -d surveillance -c "
SELECT table_name FROM information_schema.tables 
WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
ORDER BY table_name;
"

# Should show: camera_frame_master, faces, lpr, weapons, etc.
```

---

## **⚙️ STEP 5: CONFIGURATION SETUP**

### **5.1 Verify Environment File (.env):**
```bash
# Check .env file in parent directory
cat ../../.env

# Should contain:
# POSTGRES_HOST=localhost
# POSTGRES_PORT=5432  
# POSTGRES_USER=aibox_user
# POSTGRES_PASSWORD=root
# POSTGRES_SURVEILLANCE_DB=surveillance
# (Plus Azure credentials)
```

### **5.2 Verify Config.yaml:**
```bash
# Check pixtral configuration
grep -A 10 "pixtral:" config.yaml

# Should show correct batch_size, model_name, etc.
```

---

## **🧪 STEP 6: INITIAL TESTING**

### **6.1 Test Database Connection:**
```bash
source venv/bin/activate

# Test connection and table access
python3 -c "
from postgres_helper import get_surveillance_db
db = get_surveillance_db()
with db.get_connection() as conn:
    with conn.cursor() as cur:
        cur.execute('SELECT COUNT(*) FROM camera_frame_master')
        count = cur.fetchone()[0]
        print(f'✅ Database connected: {count} records')
"
```

### **6.2 Test JSON Processing:**
```bash
# Test single file processing
python3 main.py --once

# Should show:
# - PostgreSQL connection successful
# - Azure blob storage connected (if configured)
# - JSON files processed (or no new files)
```

### **6.3 Test Pixtral Worker (Issue: Wrong command usage):**
```bash
# CORRECT command (with --continuous flag)
python3 pixtral_worker_real_single_frame.py --continuous

# Should show:
# - "Starting continuous processing - Interval: 60s"
# - "Falling back to mock mode" (expected without GPU)
# - "Enhanced mock Pixtral initialized"
# - Processes every 60 seconds

# WRONG command (what we tried initially):
# python3 pixtral_worker_real_single_frame.py  # Runs once and exits
```

---

## **🚀 STEP 7: FULL SYSTEM STARTUP**

### **7.1 Start All Services (3 Terminals):**

**Terminal 1 - JSON Ingestion:**
```bash
cd /path/to/pixtral_surveillance
source venv/bin/activate
python3 main.py
```

**Terminal 2 - Pixtral Captioning:**
```bash
cd /path/to/pixtral_surveillance
source venv/bin/activate  
python3 pixtral_worker_real_single_frame.py --continuous
```

**Terminal 3 - Agent API:**
```bash
cd /path/to/pixtral_surveillance
source venv/bin/activate
python3 agent_api_endpoint_optimized.py
```

### **7.2 Expected Behavior:**
- **Terminal 1:** Shows JSON files being processed
- **Terminal 2:** Shows "Enhanced Mock" mode, processes every 60s
- **Terminal 3:** Shows API server starting on port 5001

---

## **✅ STEP 8: END-TO-END TESTING**

### **8.1 Check Database Records:**
```bash
# Check processed data
PGPASSWORD=root psql -h localhost -U aibox_user -d surveillance -c "
SELECT 
    COUNT(*) as total_frames,
    COUNT(CASE WHEN caption IS NOT NULL THEN 1 END) as captioned_frames
FROM camera_frame_master;

-- Check individual tables
SELECT COUNT(*) as face_records FROM faces;
SELECT COUNT(*) as weapon_records FROM weapons;  
SELECT COUNT(*) as lpr_records FROM lpr;
"
```

### **8.2 Test API Endpoint:**
```bash
# Test health check
curl http://localhost:5001/health

# Test search endpoint
curl -X POST http://localhost:5001/agent/search \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "test_123",
    "inputs": {"text": "surveillance footage"},
    "variables": {},
    "Vertical": "School"
  }'
```

### **8.3 Test New Data Processing:**
```bash
# Add a test JSON file to data/fr/ folder and watch logs
# Should be processed automatically by main.py
```

---

## **🔧 TROUBLESHOOTING - ISSUES WE SOLVED**

### **Issue 1: "psycopg2" module not found**
```bash
# Solution: Install binary version
pip install psycopg2-binary
# NOT: pip install psycopg2 (requires compilation)
```

### **Issue 2: PostgreSQL connection refused**
```bash
# Check PostgreSQL status
sudo systemctl status postgresql

# Start if stopped
sudo systemctl start postgresql

# Check if user exists
sudo -u postgres psql -c "\du aibox_user"
```

### **Issue 3: Database column errors**
```bash
# Apply all schema fixes we discovered
PGPASSWORD=root psql -h localhost -U aibox_user -d surveillance -c "
ALTER TABLE faces ADD COLUMN IF NOT EXISTS frame_id VARCHAR(255);
ALTER TABLE faces ADD COLUMN IF NOT EXISTS conf_interval DECIMAL(5,2);
ALTER TABLE lpr ADD COLUMN IF NOT EXISTS stopwords TEXT;
ALTER TABLE lpr ADD COLUMN IF NOT EXISTS frame_id VARCHAR(255);
ALTER TABLE lpr ADD COLUMN IF NOT EXISTS conf_interval DECIMAL(5,2);
ALTER TABLE weapons ADD COLUMN IF NOT EXISTS frame_id VARCHAR(255);
ALTER TABLE weapons ADD COLUMN IF NOT EXISTS conf_interval DECIMAL(5,2);
"
```

### **Issue 4: Pixtral runs once and exits**
```bash
# Use --continuous flag
python3 pixtral_worker_real_single_frame.py --continuous

# NOT: python3 pixtral_worker_real_single_frame.py
```

### **Issue 5: "vector" extension error**
```bash
# Use simple schema instead
PGPASSWORD=root psql -h localhost -U aibox_user -d surveillance -f schema_surveillance_postgres_simple.sql
# NOT: schema_surveillance_postgres.sql
```

### **Issue 6: Virtual environment not working with sudo**
```bash
# Use full venv path with sudo
sudo $(pwd)/venv/bin/python3 script.py
# NOT: sudo python3 script.py
```

---

## **📊 SUCCESS INDICATORS**

### **✅ System Working Correctly:**
1. **PostgreSQL:** `systemctl status postgresql` shows active
2. **Database:** Can connect and query tables
3. **JSON Processing:** Files disappear from data/ folders  
4. **Pixtral:** Shows "Enhanced Mock" mode, runs continuously
5. **API:** Returns HTTP 200 on health check
6. **Logs:** No errors in surveillance.log

### **✅ Performance Expectations:**
- **Mock Mode:** Instant caption generation
- **Database:** Records appear in tables
- **Azure:** Images upload successfully (if configured)
- **Memory:** ~2-4GB RAM usage
- **CPU:** Moderate usage for embeddings

---

## **🎯 QUICK COMMAND REFERENCE**

```bash
# Database setup
sudo apt install postgresql postgresql-contrib
sudo -u postgres createuser -P aibox_user  # password: root
sudo -u postgres createdb surveillance -O aibox_user
PGPASSWORD=root psql -h localhost -U aibox_user -d surveillance -f schema_surveillance_postgres_simple.sql

# Python environment  
python3 -m venv venv
source venv/bin/activate
pip install psycopg2-binary PyYAML Flask sentence-transformers

# Schema fixes
PGPASSWORD=root psql -h localhost -U aibox_user -d surveillance -c "
ALTER TABLE faces ADD COLUMN IF NOT EXISTS frame_id VARCHAR(255);
ALTER TABLE faces ADD COLUMN IF NOT EXISTS conf_interval DECIMAL(5,2);
ALTER TABLE lpr ADD COLUMN IF NOT EXISTS stopwords TEXT;
ALTER TABLE lpr ADD COLUMN IF NOT EXISTS frame_id VARCHAR(255);  
ALTER TABLE lpr ADD COLUMN IF NOT EXISTS conf_interval DECIMAL(5,2);
ALTER TABLE weapons ADD COLUMN IF NOT EXISTS frame_id VARCHAR(255);
ALTER TABLE weapons ADD COLUMN IF NOT EXISTS conf_interval DECIMAL(5,2);
"

# Start services (3 terminals)
python3 main.py
python3 pixtral_worker_real_single_frame.py --continuous
python3 agent_api_endpoint_optimized.py

# Test system
curl http://localhost:5001/health
PGPASSWORD=root psql -h localhost -U aibox_user -d surveillance -c "SELECT COUNT(*) FROM camera_frame_master;"
```

---

## **🏆 FINAL VERIFICATION**

Your system is working when you see:

- [ ] ✅ PostgreSQL running and accessible
- [ ] ✅ All database tables created with proper columns
- [ ] ✅ Virtual environment with all dependencies
- [ ] ✅ JSON files being processed into database
- [ ] ✅ Pixtral running in continuous mock mode
- [ ] ✅ API responding on port 5001
- [ ] ✅ No critical errors in logs
- [ ] ✅ Surveillance data flowing end-to-end

**🎉 Success: Complete surveillance system operational with mock Pixtral mode!**

*For real GPU acceleration, use the NVIDIA deployment guide on a machine with proper drivers.*
