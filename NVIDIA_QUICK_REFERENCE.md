# 🚀 **NVIDIA DEPLOYMENT - QUICK REFERENCE**

## **📋 COMPLETE DEPLOYMENT CHECKLIST**

### **✅ PRE-DEPLOYMENT (Current Machine)**
- [ ] Copy entire `pixtral_surveillance/` folder
- [ ] Ensure `.env` file is in parent directory
- [ ] Verify `config.yaml` settings
- [ ] Test files: All documentation and scripts present

### **✅ NEW NVIDIA MACHINE SETUP**

#### **🔧 System Setup (Automated)**
```bash
cd pixtral_surveillance
./nvidia_setup_script.sh
sudo reboot
```

#### **🗄️ Database Setup (Manual)**
```bash
# After reboot
sudo -u postgres createuser -P aibox_user  # password: root
sudo -u postgres createdb surveillance -O aibox_user
source venv/bin/activate
PGPASSWORD=root psql -h localhost -U aibox_user -d surveillance -f schema_surveillance_postgres_simple.sql

# Apply schema fixes (critical!)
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

#### **🧪 Verification**
```bash
./verify_nvidia_setup.py
# Should show all green checkmarks for real Pixtral mode
```

#### **🚀 Service Startup (3 Terminals)**
```bash
# Terminal 1
python3 main.py

# Terminal 2  
python3 pixtral_worker_real_single_frame.py --continuous

# Terminal 3
python3 agent_api_endpoint_optimized.py
```

---

## **🎯 SUCCESS INDICATORS**

### **✅ Real Pixtral Mode Working:**
- `nvidia-smi` shows GPU activity
- Pixtral logs show: "✅ VLLM model loaded successfully"
- Processing time: 2-5 seconds per image (not instant)
- Logs show: "Mode: Real VLLM" (not "Enhanced Mock")

### **✅ Database Processing:**
- JSON files disappear from `data/` folders
- Database records increase
- Captions appear in `camera_frame_master` table

### **✅ API Functioning:**
- `curl http://localhost:5001/health` returns 200
- Search API returns surveillance results

---

## **⚡ PERFORMANCE COMPARISON**

| Mode | Processing Speed | GPU Usage | Quality |
|------|------------------|-----------|---------|
| **Mock Mode** | Instant | None | Test captions |
| **Real VLLM** | 2-5 seconds | High | Real AI captions |

---

## **🔧 QUICK TROUBLESHOOTING**

### **Issue: Falls back to mock mode**
```bash
# Check GPU
nvidia-smi
python3 -c "import torch; print(torch.cuda.is_available())"

# Reinstall PyTorch CUDA
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

### **Issue: Out of GPU memory**
```bash
# Reduce batch size in config.yaml
batch_size: 5  # Instead of 15
```

### **Issue: Database errors**
```bash
# Restart PostgreSQL
sudo systemctl restart postgresql

# Check connection
PGPASSWORD=root psql -h localhost -U aibox_user -d surveillance -c "SELECT 1;"
```

---

## **📊 MONITORING COMMANDS**

```bash
# Watch GPU usage
watch -n 1 nvidia-smi

# Monitor Pixtral processing
tail -f pixtral_real_single.log

# Check database activity
PGPASSWORD=root psql -h localhost -U aibox_user -d surveillance -c "
SELECT COUNT(*) as total_frames, 
       COUNT(CASE WHEN caption IS NOT NULL THEN 1 END) as captioned_frames
FROM camera_frame_master;
"

# Test API
curl -X POST http://localhost:5001/agent/search \
  -H "Content-Type: application/json" \
  -d '{"session_id": "test", "inputs": {"text": "surveillance"}, "variables": {}}'
```

---

## **🎉 DEPLOYMENT SUCCESS CRITERIA**

- [ ] ✅ NVIDIA GPU detected and drivers loaded
- [ ] ✅ CUDA available and functioning  
- [ ] ✅ PyTorch CUDA support working
- [ ] ✅ VLLM imports successfully
- [ ] ✅ PostgreSQL database connected
- [ ] ✅ Real Pixtral mode initializes (not mock)
- [ ] ✅ All 3 services running without errors
- [ ] ✅ API responds to health checks
- [ ] ✅ Surveillance data processing successfully

**🏆 When all criteria are met, you have a fully operational enterprise-grade Pixtral surveillance system with real GPU acceleration!**
