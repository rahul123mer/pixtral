# 🚀 **COMPLETE NVIDIA DEPLOYMENT GUIDE - PIXTRAL SURVEILLANCE SYSTEM**

## **📋 DEFINITIVE STEP-BY-STEP SETUP FOR NEW NVIDIA MACHINE**

*Based on all resolved issues and proven working configuration*

---

## **🎯 PREREQUISITES**

### **Hardware Requirements:**
- ✅ NVIDIA GPU (GTX 1080+, RTX series, A100, L4, etc.)
- ✅ At least 16GB RAM (32GB+ recommended)
- ✅ At least 50GB free disk space
- ✅ Ubuntu 20.04+ or compatible Linux

### **Software Requirements:**
- ✅ Sudo access
- ✅ Internet connection
- ✅ Python 3.8+

---

## **🔧 STEP 1: SYSTEM PREPARATION**

### **1.1 Update System:**
```bash
sudo apt update && sudo apt upgrade -y
```

### **1.2 Install Essential Tools:**
```bash
sudo apt install -y git wget curl build-essential python3-pip python3-venv
```

### **1.3 Check GPU Detection:**
```bash
lspci | grep -i nvidia
# Should show your NVIDIA GPU
```

---

## **⚡ STEP 2: NVIDIA GPU DRIVERS & CUDA**

### **2.1 Check Available Drivers:**
```bash
ubuntu-drivers devices
```

### **2.2 Install NVIDIA Drivers:**
```bash
# Install recommended driver (adjust version based on your output)
sudo apt install nvidia-driver-535 nvidia-dkms-535

# OR for newer GPUs:
sudo apt install nvidia-driver-550 nvidia-dkms-550

# OR for latest:
sudo apt install nvidia-driver-560 nvidia-dkms-560
```

### **2.3 Install CUDA Toolkit:**
```bash
# Add NVIDIA repository
wget https://developer.download.nvidia.com/compute/cuda/repos/ubuntu2204/x86_64/cuda-keyring_1.0-1_all.deb
sudo dpkg -i cuda-keyring_1.0-1_all.deb
sudo apt-get update

# Install CUDA
sudo apt-get install cuda
```

### **2.4 REBOOT SYSTEM:**
```bash
sudo reboot
```

### **2.5 Verify GPU Installation:**
```bash
nvidia-smi
# Should show GPU info with driver version

nvcc --version
# Should show CUDA compiler version
```

---

## **📁 STEP 3: PROJECT SETUP**

### **3.1 Clone/Copy Project:**
```bash
cd /home/$(whoami)
# Copy your pixtral_surveillance folder here
# Ensure you have all files including .env, config.yaml, etc.
```

### **3.2 Navigate to Project:**
```bash
cd /path/to/your/pixtral_surveillance
```

### **3.3 Create Virtual Environment:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### **3.4 Install Python Dependencies:**
```bash
# Install requirements with GPU support
pip install --upgrade pip
pip install -r requirements.txt

# Verify VLLM installation with CUDA
python3 -c "
import torch
print(f'PyTorch CUDA Available: {torch.cuda.is_available()}')
print(f'CUDA Device Count: {torch.cuda.device_count()}')
if torch.cuda.is_available():
    print(f'CUDA Device: {torch.cuda.get_device_name(0)}')
"
```

---

## **🗄️ STEP 4: POSTGRESQL SETUP**

### **4.1 Install PostgreSQL:**
```bash
sudo apt install -y postgresql postgresql-contrib postgresql-client-common
sudo systemctl start postgresql
sudo systemctl enable postgresql
```

### **4.2 Create Database User & Database:**
```bash
# Create user
sudo -u postgres createuser -P aibox_user
# When prompted, enter password: root

# Create database
sudo -u postgres createdb surveillance -O aibox_user

# Grant privileges
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE surveillance TO aibox_user;"
```

### **4.3 Load Database Schema:**
```bash
source venv/bin/activate
PGPASSWORD=root psql -h localhost -U aibox_user -d surveillance -f schema_surveillance_postgres_simple.sql
```

### **4.4 Add Missing Columns (from our resolved issues):**
```bash
PGPASSWORD=root psql -h localhost -U aibox_user -d surveillance -c "
-- Add all missing columns we discovered
ALTER TABLE faces ADD COLUMN IF NOT EXISTS frame_id VARCHAR(255);
ALTER TABLE faces ADD COLUMN IF NOT EXISTS conf_interval DECIMAL(5,2);
ALTER TABLE lpr ADD COLUMN IF NOT EXISTS stopwords TEXT;
ALTER TABLE lpr ADD COLUMN IF NOT EXISTS frame_id VARCHAR(255);
ALTER TABLE lpr ADD COLUMN IF NOT EXISTS conf_interval DECIMAL(5,2);
ALTER TABLE weapons ADD COLUMN IF NOT EXISTS frame_id VARCHAR(255);
ALTER TABLE weapons ADD COLUMN IF NOT EXISTS conf_interval DECIMAL(5,2);

SELECT 'All schema fixes applied successfully!' as status;
"
```

---

## **⚙️ STEP 5: CONFIGURATION**

### **5.1 Verify Environment File:**
```bash
# Check root .env file exists
ls -la ../../.env

# Should contain:
# POSTGRES_HOST=localhost
# POSTGRES_PORT=5432
# POSTGRES_USER=aibox_user
# POSTGRES_PASSWORD=root
# POSTGRES_SURVEILLANCE_DB=surveillance
# (Plus your Azure credentials)
```

### **5.2 Verify Config.yaml:**
```bash
# Check config.yaml has correct settings
grep -A 20 "pixtral:" config.yaml

# Should show:
# pixtral:
#   model_name: "mistralai/Pixtral-12B-2409"
#   use_vllm: true
#   batch_size: 15
```

---

## **🧪 STEP 6: TEST REAL PIXTRAL MODE**

### **6.1 Test GPU VLLM Initialization:**
```bash
source venv/bin/activate

# Test VLLM with your GPU
python3 -c "
from vllm import LLM
import torch
print('🔍 Testing VLLM GPU initialization...')
print(f'CUDA Available: {torch.cuda.is_available()}')
print(f'GPU Count: {torch.cuda.device_count()}')

# This should work without errors on GPU machine
try:
    # Test VLLM initialization (will take a few minutes)
    llm = LLM(model='mistralai/Pixtral-12B-2409', tokenizer_mode='mistral')
    print('✅ VLLM initialization successful!')
    print('🎯 Real Pixtral mode will work!')
except Exception as e:
    print(f'❌ VLLM initialization failed: {e}')
"
```

### **6.2 Test Pixtral Worker (Single Frame):**
```bash
# Test single frame processing
python3 pixtral_worker_real_single_frame.py --single-frame 1

# Should show:
# "🤖 Initializing REAL VLLM Pixtral mode"
# "✅ VLLM model loaded successfully"
# NOT "Falling back to mock mode"
```

---

## **🚀 STEP 7: FULL SYSTEM STARTUP**

### **7.1 Terminal 1 - JSON Ingestion Service:**
```bash
cd /path/to/pixtral_surveillance
source venv/bin/activate
python3 main.py
```

### **7.2 Terminal 2 - Real Pixtral Captioning:**
```bash
cd /path/to/pixtral_surveillance
source venv/bin/activate
python3 pixtral_worker_real_single_frame.py --continuous
```

### **7.3 Terminal 3 - Agent API Service:**
```bash
cd /path/to/pixtral_surveillance
source venv/bin/activate
python3 agent_api_endpoint_optimized.py
```

---

## **✅ STEP 8: VERIFICATION STEPS**

### **8.1 Check Real Pixtral Mode:**
```bash
# Check Pixtral logs for real mode confirmation
tail -f pixtral_real_single.log

# Should show:
# "✅ VLLM model loaded successfully"
# "Pixtral Worker initialized - Mode: Real VLLM"
# NOT "Enhanced Mock" or "Falling back to mock mode"
```

### **8.2 Test Database Processing:**
```bash
# Check database records
source venv/bin/activate
PGPASSWORD=root psql -h localhost -U aibox_user -d surveillance -c "
SELECT COUNT(*) as master_records FROM camera_frame_master;
SELECT COUNT(*) as captioned_frames FROM camera_frame_master WHERE caption IS NOT NULL;
SELECT caption FROM camera_frame_master WHERE caption IS NOT NULL LIMIT 3;
"
```

### **8.3 Test Agent API:**
```bash
# Test API endpoint
curl -X POST http://localhost:5001/agent/search \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "test_123",
    "inputs": {"text": "surveillance footage"},
    "variables": {},
    "Vertical": "School"
  }'
```

---

## **🎯 EXPECTED PERFORMANCE WITH GPU**

### **Real Pixtral vs Mock Mode:**
- **Mock Mode:** Instant captions
- **Real Pixtral Mode:** 2-5 seconds per image (high quality)
- **Batch Processing:** 15 images efficiently processed
- **GPU Memory:** Will use several GB of VRAM

---

## **🔧 TROUBLESHOOTING**

### **Issue: VLLM fails to initialize**
```bash
# Check CUDA installation
nvidia-smi
nvcc --version

# Check PyTorch CUDA
python3 -c "import torch; print(torch.cuda.is_available())"

# Reinstall PyTorch with CUDA
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

### **Issue: Out of GPU memory**
```bash
# Reduce batch size in config.yaml
# Change: batch_size: 15 -> batch_size: 5
```

### **Issue: Database connection fails**
```bash
# Check PostgreSQL status
sudo systemctl status postgresql
sudo systemctl restart postgresql

# Test connection manually
PGPASSWORD=root psql -h localhost -U aibox_user -d surveillance -c "SELECT 1;"
```

---

## **🎉 SUCCESS CONFIRMATION**

Your system is working perfectly when you see:

1. **Real Pixtral Mode:** Logs show "VLLM model loaded successfully"
2. **GPU Usage:** `nvidia-smi` shows GPU memory usage
3. **Processing Speed:** 2-5 seconds per image (not instant mock)
4. **Database Storage:** Captions being stored in database
5. **API Responses:** Search API returns results

---

## **⚡ PERFORMANCE OPTIMIZATION**

### **For High Volume Processing:**
```yaml
# config.yaml optimizations
pixtral:
  batch_size: 15          # Max batch size
  process_interval: 30    # Process every 30 seconds
  max_model_len: 32768    # Full context length
```

### **For Memory Efficiency:**
```yaml
# config.yaml for limited GPU memory
pixtral:
  batch_size: 5           # Smaller batches
  max_model_len: 16384    # Reduced context
```

---

## **🎯 FINAL COMMANDS SUMMARY**

```bash
# Complete setup sequence
sudo apt update && sudo apt install nvidia-driver-535 cuda
sudo reboot
sudo apt install postgresql postgresql-contrib
cd /path/to/pixtral_surveillance
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
sudo -u postgres createuser -P aibox_user  # password: root
sudo -u postgres createdb surveillance -O aibox_user
PGPASSWORD=root psql -h localhost -U aibox_user -d surveillance -f schema_surveillance_postgres_simple.sql

# Start services (3 terminals)
python3 main.py
python3 pixtral_worker_real_single_frame.py --continuous
python3 agent_api_endpoint_optimized.py
```

**🏆 Your enterprise-grade Pixtral surveillance system with real GPU acceleration is now operational!**
