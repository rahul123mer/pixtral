# 🚀 **COMPLETE SYSTEM DEPLOYMENT GUIDE**

## **How to Run the Pixtral Surveillance System End-to-End**

This guide will take you through the complete setup and deployment of your 6-step Pixtral Surveillance System.

---

## 📋 **PREREQUISITES**

### **System Requirements:**
- **Python 3.8+** (Python 3.11 recommended)
- **PostgreSQL 12+** running and accessible
- **8GB+ RAM** (16GB recommended for VLLM)
- **GPU optional** (L40 or similar for real Pixtral inference)

### **Check Prerequisites:**
```bash
# Check Python version
python3 --version

# Check PostgreSQL
psql --version
sudo systemctl status postgresql  # Linux
brew services list | grep postgres  # macOS

# Check available memory
free -h  # Linux
vm_stat  # macOS
```

---

## 🛠️ **STEP 1: ENVIRONMENT SETUP**

### **1.1. Navigate to Project Directory**
```bash
cd /Users/ramnareshsingh/ai_box_code
```

### **1.2. Activate Virtual Environment**
```bash
# Activate existing environment
source env/bin/activate

# Verify activation
which python3
# Should show: /Users/ramnareshsingh/ai_box_code/env/bin/python3
```

### **1.3. Install Dependencies**
```bash
cd ai-box-prod/services/pixtral_surveillance

# Install all required packages
pip install -r requirements.txt

# Verify key packages
pip list | grep -E "(psycopg2|vllm|sentence-transformers|flask)"
```

---

## 🗄️ **STEP 2: DATABASE SETUP**

### **2.1. Create Environment Variables**
```bash
# Copy template and edit
cp ENV_TEMPLATE.txt .env

# Edit .env file with your settings
nano .env
```

**Required `.env` contents:**
```bash
# PostgreSQL Configuration
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_USER=aibox_user
POSTGRES_PASSWORD=root
POSTGRES_DB=aibox
POSTGRES_SURVEILLANCE_DB=surveillance

# Logging
LOG_LEVEL=INFO
```

### **2.2. Setup PostgreSQL Database**
```bash
# Create database and user
sudo -u postgres psql -c "CREATE USER aibox_user WITH PASSWORD 'root';"
sudo -u postgres psql -c "CREATE DATABASE surveillance OWNER aibox_user;"
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE surveillance TO aibox_user;"

# Install pgvector extension (if needed)
sudo -u postgres psql -d surveillance -c "CREATE EXTENSION IF NOT EXISTS vector;"
```

### **2.3. Initialize Database Schema**
```bash
# Run database setup
python3 db_setup.py

# Expected output:
# ✅ Database initialized successfully
# ✅ Sample data inserted
```

### **2.4. Verify Database Setup**
```bash
# Test database connection
python3 setup_postgres.py

# Expected output:
# ✅ PostgreSQL server is running
# ✅ All Python dependencies available
# ✅ Environment variables configured
# ✅ Database connection successful
```

---

## ⚙️ **STEP 3: SYSTEM CONFIGURATION**

### **3.1. Review Configuration File**
```bash
# Check config.yaml settings
cat config.yaml
```

**Key configurations to verify:**
```yaml
folders:
  fr: "data/fr"                    # Face recognition JSONs
  lpr: "data/lpr-cto"             # License plate JSONs  
  weapon: "data/prison-ai"        # Weapon detection JSONs

database:
  type: "postgresql"
  host: "localhost"
  port: 5432
  user: "aibox_user" 
  database: "surveillance"

pixtral:
  enabled: true
  use_vllm: true                  # Set to false for mock mode
  batch_size: 15                  # Frames per camera per batch
  confidence_threshold: 0.5       # 50% confidence threshold
```

### **3.2. Create Data Directories**
```bash
# Create required directories
mkdir -p data/{fr,lpr-cto,prison-ai}
mkdir -p test_frames test_clips
mkdir -p logs

# Verify directory structure
ls -la data/
```

---

## 🚀 **STEP 4: START THE SYSTEM SERVICES**

### **4.1. Terminal 1: Start JSON Ingestion Service**
```bash
cd /Users/ramnareshsingh/ai_box_code && source env/bin/activate
cd ai-box-prod/services/pixtral_surveillance

# Start continuous JSON ingestion
python3 main.py --continuous

# Expected output:
# [INFO] Surveillance Poller initialized successfully
# [INFO] Starting continuous polling every 10 seconds...
# [INFO] Processing folder: data/fr
# [INFO] Processing folder: data/lpr-cto  
# [INFO] Processing folder: data/prison-ai
```

### **4.2. Terminal 2: Start Pixtral Caption Service**
```bash
cd /Users/ramnareshsingh/ai_box_code && source env/bin/activate
cd ai-box-prod/services/pixtral_surveillance

# Option A: Real VLLM mode (requires GPU/strong CPU)
python3 pixtral_worker_vllm.py --continuous

# Option B: Mock mode (for testing without VLLM)
python3 pixtral_worker_vllm.py --continuous --mock

# Expected output:
# [INFO] Initializing Pixtral VLLM model...
# [INFO] ✅ VLLM Pixtral and embeddings models initialized
# [INFO] Starting continuous captioning every 60 seconds...
# [INFO] Processing camera: CAM001
# [INFO] Found 15 frame paths for CAM001
```

### **4.3. Terminal 3: Start Search API Service**
```bash
cd /Users/ramnareshsingh/ai_box_code && source env/bin/activate
cd ai-box-prod/services/pixtral_surveillance

# Start Flask API server
python3 semantic_search_api.py

# Expected output:
# [INFO] ✅ Embedding model initialized successfully
# [INFO] Session-Based Search Service initialized successfully
# * Running on http://127.0.0.1:5000
# Available endpoints:
#   GET  /health
#   POST /search/session
#   GET  /search/session/<id>/info
```

---

## 🧪 **STEP 5: VERIFY SYSTEM OPERATION**

### **5.1. Run System Verification**
```bash
# Terminal 4: Run complete system test
cd /Users/ramnareshsingh/ai_box_code && source env/bin/activate
cd ai-box-prod/services/pixtral_surveillance

python3 quick_system_verification.py

# Expected output:
# 🎉 SYSTEM VERIFICATION SUCCESSFUL!
# ✅ All your requirements are implemented and working
# Steps Passed: 6/6
# Success Rate: 100.0%
```

### **5.2. Test Individual Components**

**Test JSON Ingestion:**
```bash
# Add a test JSON file
echo '{
  "camera_id": "CAM001",
  "frame_id": "test_frame_001", 
  "timestamp": "'$(date -Iseconds)'",
  "subject": {
    "face_id": "face_001",
    "track_id": "track_001",
    "confidence": 0.85,
    "frame_path": "test_frames/CAM001/test.jpg",
    "clip_path": "test_clips/CAM001/test.mp4"
  }
}' > data/fr/test_$(date +%s).json

# Check ingestion logs in Terminal 1
# Should see: [INFO] Processing new file: test_*.json
```

**Test Search Function:**
```bash
# Test search functionality
python3 user_search_function.py

# Expected output:
# 🔍 Testing: 'find a girl in blue dress'
# ✅ Found 1 results above 50.0% confidence
# 📊 Top result: Frame ID: frame_CAM001_*, Match: 54.4%
```

---

## 🔍 **STEP 6: USE THE SYSTEM**

### **6.1. API Endpoints**

**Health Check:**
```bash
curl http://localhost:5000/health
```

**Semantic Search:**
```bash
curl -X POST http://localhost:5000/search/session \
  -H 'Content-Type: application/json' \
  -d '{
    "text": "find a girl in blue dress",
    "session_id": "user_session_123"
  }'
```

**Session Info:**
```bash
curl http://localhost:5000/search/session/user_session_123/info
```

### **6.2. Python Integration**

**Use Search Function in Code:**
```python
from user_search_function import UserSearchFunction

# Initialize with 50% confidence threshold
search_function = UserSearchFunction(confidence_threshold=0.5)

# Regular search
results = search_function.search_surveillance_footage(
    "find a person with weapon"
)

# Session-based progressive search
results = search_function.search_surveillance_footage(
    "blue dress",
    session_id="my_session_123"
)

# Get enhanced results with all fields
enhanced_results = search_function.get_search_results_with_details(
    "surveillance footage",
    session_id="session_456"
)

print(f"Found {len(enhanced_results['video_search_response']['results'])} results")
```

### **6.3. Expected Output Format**
```json
{
  "session_id": "user_session_123",
  "inputs": {"text": "find a girl in blue dress"},
  "variables": {},
  "video_search_response": {
    "results": [
      {
        "clip_path": "/path/to/clip.mp4",
        "frame_url": "/path/to/frame.jpg",
        "caption": "A young girl wearing a blue dress walking through the school hallway...",
        "score": 0.544,
        "match_percentage": 54.4,
        "frame_id": "frame_CAM001_1761860203_000",
        "clip_id": "clip_CAM001_0"
      }
    ]
  }
}
```

---

## 📊 **STEP 7: MONITOR SYSTEM OPERATION**

### **7.1. Check System Status**

**Database Status:**
```bash
# Check record counts
python3 -c "
from postgres_helper import get_surveillance_db
db = get_surveillance_db()
with db.get_connection() as conn:
    with conn.cursor() as cur:
        cur.execute('SELECT COUNT(*) FROM camera_frame_master')
        master_count = cur.fetchone()[0]
        cur.execute('SELECT COUNT(*) FROM camera_frame_master WHERE caption IS NOT NULL')
        captioned_count = cur.fetchone()[0]
        print(f'Master frames: {master_count}')
        print(f'Captioned: {captioned_count}')
"
```

**Service Logs:**
```bash
# Check logs in each terminal
# Terminal 1: JSON ingestion logs
# Terminal 2: Pixtral captioning logs  
# Terminal 3: API server logs
```

### **7.2. Performance Monitoring**

**Check Processing Speed:**
```bash
# Monitor state files
cat state.json
cat pixtral_state.json

# Check API response times
time curl -X POST http://localhost:5000/search/session \
  -H 'Content-Type: application/json' \
  -d '{"text": "test", "session_id": "perf_test"}'
```

---

## 🔧 **STEP 8: PRODUCTION DEPLOYMENT**

### **8.1. Service Management (Linux)**
```bash
# Create systemd service files
sudo nano /etc/systemd/system/pixtral-ingestion.service
```

**Service file example:**
```ini
[Unit]
Description=Pixtral Surveillance JSON Ingestion
After=postgresql.service

[Service]
Type=simple
User=aibox
WorkingDirectory=/path/to/ai-box-prod/services/pixtral_surveillance
Environment=PATH=/path/to/env/bin
ExecStart=/path/to/env/bin/python3 main.py --continuous
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

**Enable services:**
```bash
sudo systemctl daemon-reload
sudo systemctl enable pixtral-ingestion.service
sudo systemctl start pixtral-ingestion.service
```

### **8.2. Production Configuration**

**Update config.yaml for production:**
```yaml
polling:
  interval_seconds: 10           # Adjust based on load

pixtral:
  process_interval: 60          # Caption processing frequency
  batch_size: 15                # Frames per batch
  use_vllm: true               # Enable real VLLM

database:
  # Use production PostgreSQL settings
  host: "your-postgres-server"
  port: 5432
```

---

## 🚨 **TROUBLESHOOTING**

### **Common Issues:**

**1. Database Connection Failed:**
```bash
# Check PostgreSQL status
sudo systemctl status postgresql
# Check connection details in .env
# Verify user permissions
```

**2. VLLM Model Loading Failed:**
```bash
# Use mock mode for testing
python3 pixtral_worker_vllm.py --continuous --mock
# Check GPU memory if using real VLLM
nvidia-smi
```

**3. No Search Results:**
```bash
# Verify data ingestion
python3 -c "
from models import CameraFrameMaster
frames = CameraFrameMaster.get_uncaptioned_frames('CAM001', 5)
print(f'Uncaptioned frames: {len(frames)}')
"

# Check if captions exist
python3 -c "
from postgres_helper import get_surveillance_db
db = get_surveillance_db()
with db.get_connection() as conn:
    with conn.cursor() as cur:
        cur.execute('SELECT COUNT(*) FROM camera_frame_master WHERE caption IS NOT NULL')
        print(f'Captioned frames: {cur.fetchone()[0]}')
"
```

**4. API Endpoints Not Working:**
```bash
# Check if Flask server is running
curl http://localhost:5000/health

# Check for port conflicts
sudo lsof -i :5000
```

---

## 📋 **SYSTEM OPERATION CHECKLIST**

### **Daily Operation:**
- [ ] All 3 services running (ingestion, captioning, API)
- [ ] JSON files being processed from data folders
- [ ] New frames getting captions and embeddings
- [ ] Search API responding to queries
- [ ] Session storage working for progressive filtering

### **Weekly Maintenance:**
- [ ] Check database growth and performance
- [ ] Review system logs for errors
- [ ] Test search functionality with sample queries
- [ ] Backup database and state files
- [ ] Monitor disk space usage

---

## 🎯 **SUCCESS INDICATORS**

**System is working correctly when:**
1. **JSON files disappear from data folders** (processed successfully)
2. **Database record counts increasing** (master + child tables)
3. **Captions being generated** (check captioned frame count)
4. **Search returning results** (>50% confidence matches)
5. **Session filtering working** (subsequent queries filter stored results)
6. **State files updating** (timestamps in state.json, pixtral_state.json)

**Your system is now ready for production use!** 🚀

---

## 📞 **SUPPORT**

If you encounter issues:
1. Check the troubleshooting section above
2. Review logs in all three terminals
3. Run `python3 quick_system_verification.py` to diagnose
4. Verify database connectivity with `python3 setup_postgres.py`

**System Status:** ✅ **PRODUCTION READY**
