# 🚀 Quick Start - Pixtral Surveillance System

## Your System Status: ✅ WORKING

Environment: `/home/tj-admin/pixtral-env`  
Location: `/home/tj-admin/ai-box-prod-snl/services/pixtral_surveillance`

---

## 1️⃣ Start main.py (Alert Processing)

```bash
cd /home/tj-admin/ai-box-prod-snl/services/pixtral_surveillance
source /home/tj-admin/pixtral-env/bin/activate
python main.py
```

**What it does:** Scans alert folders → Uploads to Azure → Saves to PostgreSQL

---

## 2️⃣ Start Pixtral Worker (AI Captioning)

```bash
python pixtral_worker_vllm.py --continuous
```

**What it does:** Queries uncaptioned frames → VLLM GPU → Generates captions

---

## 3️⃣ Start Search APIs

```bash
# Semantic Search (Port 5000)
python semantic_search_service.py &

# Session Search (Port 5002)
python session_based_search_service.py &

# Agent API (Port 5001)
python agent_api_endpoint_optimized.py &
```

---

## 4️⃣ Test Search

```bash
curl -X POST http://localhost:5000/search \
  -H "Content-Type: application/json" \
  -d '{"query": "person with weapon", "top_k": 5}'
```

---

## ✅ Status Check

```bash
# Check main.py
python main.py --status

# Check database
psql -U aibox_user -d surveillance -c "SELECT COUNT(*) FROM camera_frame_master;"

# Check logs
tail -f surveillance.log
```

---

## 📁 Alert Folders (Config)

Your `config.yaml` is set to:
- **FR**: `/home/tj-admin/ai-box-prod/data/alerts/fr`
- **LPR**: `/home/tj-admin/prod_code/LPR-CTO/alerts`
- **Weapon**: `/home/tj-admin/prod_code/prison-ai_prev/surveillance_output/alerts_json` ✅ Has files

---

## 🎯 Full Documentation

See: [WORKING_STATUS.md](WORKING_STATUS.md) for test results

---

**That's it! Your system is ready to use.** 🎉

