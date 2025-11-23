# 🚀 **SCRIPT EXECUTION ORDER - END-TO-END SETUP**

## **📋 STEP-BY-STEP SCRIPT EXECUTION GUIDE**

*Based on all issues we solved during our setup session*

---

## **🎯 OPTION 1: FASTEST SETUP (RECOMMENDED)**

### **Single Command Setup:**
```bash
cd /home/tjadmin/rohit/ai-box-prod/services/pixtral_surveillance

# Run the complete automated local setup (addresses all issues we faced)
./local_setup_script.sh
```

**What this script does:**
- ✅ Installs PostgreSQL
- ✅ Creates database user and database  
- ✅ Sets up Python virtual environment
- ✅ Installs all dependencies (including psycopg2-binary fix)
- ✅ Loads database schema with compatibility fixes
- ✅ Adds all missing columns we discovered
- ✅ Tests everything before completion

---

## **🎯 OPTION 2: STEP-BY-STEP MANUAL EXECUTION**

### **Step 1: Database Setup**
```bash
# Option A: Use PostgreSQL setup script
./run_postgres_setup.sh

# Option B: Use Python database setup
sudo python3 setup_database_complete.py --install
python3 setup_database_complete.py --setup-only
```

### **Step 2: Python Environment**
```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install requirements
pip install -r requirements.txt
```

### **Step 3: Database Schema**
```bash
# Load schema (use simple version - no vector extension)
source venv/bin/activate
PGPASSWORD=root psql -h localhost -U aibox_user -d surveillance -f schema_surveillance_postgres_simple.sql

# Apply compatibility fixes (critical for our setup)
python3 -c "
import psycopg2
conn = psycopg2.connect(
    host='localhost',
    database='surveillance', 
    user='aibox_user',
    password='root'
)
cur = conn.cursor()

# Add all missing columns we discovered
cur.execute('ALTER TABLE faces ADD COLUMN IF NOT EXISTS frame_id VARCHAR(255);')
cur.execute('ALTER TABLE faces ADD COLUMN IF NOT EXISTS conf_interval DECIMAL(5,2);')
cur.execute('ALTER TABLE lpr ADD COLUMN IF NOT EXISTS stopwords TEXT;')
cur.execute('ALTER TABLE lpr ADD COLUMN IF NOT EXISTS frame_id VARCHAR(255);')
cur.execute('ALTER TABLE lpr ADD COLUMN IF NOT EXISTS conf_interval DECIMAL(5,2);')
cur.execute('ALTER TABLE weapons ADD COLUMN IF NOT EXISTS frame_id VARCHAR(255);')
cur.execute('ALTER TABLE weapons ADD COLUMN IF NOT EXISTS conf_interval DECIMAL(5,2);')

conn.commit()
conn.close()
print('✅ Schema compatibility fixes applied')
"
```

### **Step 4: System Verification**
```bash
# Test complete system
python3 test_complete_end_to_end_system.py
```

---

## **🎯 OPTION 3: NVIDIA GPU SETUP (For Real Pixtral Mode)**

### **Step 1: NVIDIA System Setup**
```bash
# Run NVIDIA setup (installs drivers, CUDA, etc.)
./nvidia_setup_script.sh

# Reboot system (required for GPU drivers)
sudo reboot
```

### **Step 2: Database Setup After Reboot**
```bash
# After reboot, setup database
./local_setup_script.sh
```

### **Step 3: Verify NVIDIA Setup**
```bash
# Verify complete NVIDIA setup
python3 verify_nvidia_setup.py
```

---

## **🚀 SERVICE STARTUP (After Setup)**

### **Start All Services (3 Terminals):**

**Terminal 1 - JSON Ingestion:**
```bash
cd /home/tjadmin/rohit/ai-box-prod/services/pixtral_surveillance
source venv/bin/activate
python3 main.py
```

**Terminal 2 - Pixtral Captioning:**
```bash
cd /home/tjadmin/rohit/ai-box-prod/services/pixtral_surveillance
source venv/bin/activate
python3 pixtral_worker_real_single_frame.py --continuous
```

**Terminal 3 - Agent API:**
```bash
cd /home/tjadmin/rohit/ai-box-prod/services/pixtral_surveillance
source venv/bin/activate
python3 agent_api_endpoint_optimized.py
```

---

## **✅ VERIFICATION COMMANDS**

### **Quick System Check:**
```bash
# Check PostgreSQL
sudo systemctl status postgresql

# Check database connection
PGPASSWORD=root psql -h localhost -U aibox_user -d surveillance -c "SELECT COUNT(*) FROM camera_frame_master;"

# Check API health
curl http://localhost:5001/health

# Check Python imports
source venv/bin/activate
python3 -c "import psycopg2; import yaml; import flask; print('✅ All imports working')"
```

### **Complete System Test:**
```bash
# Run comprehensive end-to-end test
python3 test_complete_end_to_end_system.py
```

---

## **🔧 TROUBLESHOOTING SCRIPTS**

### **If PostgreSQL Issues:**
```bash
# Use dedicated PostgreSQL setup
./run_postgres_setup.sh
```

### **If Schema Issues:**
```bash
# Apply manual schema fixes
PGPASSWORD=root psql -h localhost -U aibox_user -d surveillance -f complete_schema_fix.sql
```

### **If Dependency Issues:**
```bash
# Reinstall in virtual environment
source venv/bin/activate
pip install --force-reinstall -r requirements.txt
```

---

## **📊 SUCCESS INDICATORS**

| Script | Success Indicator | Next Step |
|--------|------------------|-----------|
| `local_setup_script.sh` | Shows "LOCAL SETUP COMPLETE!" | Start services |
| `nvidia_setup_script.sh` | Shows "Reboot required" | Reboot system |
| `verify_nvidia_setup.py` | Shows "✅ All checks passed" | Start services |
| `test_complete_end_to_end_system.py` | Shows test results | System ready |

---

## **🎯 RECOMMENDED EXECUTION FOR YOUR SETUP**

Based on our troubleshooting session:

### **For Local Testing (Mock Mode):**
```bash
# Single command - addresses all issues we solved
./local_setup_script.sh

# Then start services in 3 terminals
python3 main.py
python3 pixtral_worker_real_single_frame.py --continuous  
python3 agent_api_endpoint_optimized.py
```

### **For Production (GPU Mode):**
```bash
# GPU setup first
./nvidia_setup_script.sh
sudo reboot

# After reboot - database setup
./local_setup_script.sh

# Verify everything
python3 verify_nvidia_setup.py

# Start services
# Same 3 terminals as above
```

---

## **🏆 FINAL EXECUTION SUMMARY**

**One-liner for complete local setup:**
```bash
cd /home/tjadmin/rohit/ai-box-prod/services/pixtral_surveillance && ./local_setup_script.sh
```

**Result:** Complete surveillance system ready for testing! 🚀
