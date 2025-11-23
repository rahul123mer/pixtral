# 🚀 **QUICK START - RUN YOUR SYSTEM IN 5 MINUTES**

## ✅ **SYSTEM STATUS: READY TO RUN**

Your Pixtral Surveillance System is **fully implemented and tested** (100% success rate). Here's how to start it:

---

## 🎯 **WHAT YOU NEED: 3 TERMINALS**

Open **3 separate terminal windows/tabs** and run these commands:

---

## 📊 **TERMINAL 1: JSON INGESTION SERVICE**

**Purpose:** Monitors `data/` folders and ingests JSON files into database

```bash
# Copy and paste these commands:
cd /Users/ramnareshsingh/ai_box_code
source env/bin/activate
cd ai-box-prod/services/pixtral_surveillance
python3 main.py --continuous
```

**Expected Output:**
```
[INFO] Surveillance Poller initialized successfully
[INFO] Starting continuous polling every 10 seconds...
[INFO] Processing folder: data/fr
[INFO] Processing folder: data/lpr-cto
[INFO] Processing folder: data/prison-ai
[INFO] No new files found in data/fr
[INFO] No new files found in data/lpr-cto
[INFO] No new files found in data/prison-ai
```

**What it does:**
- Scans `/data/fr/`, `/data/lpr-cto/`, `/data/prison-ai/` every 10 seconds
- Ingests new JSON files into `faces`, `weapons`, `lpr` tables
- Links records to `camera_frame_master` with foreign keys
- Updates `state.json` to prevent duplicate processing

---

## 🎨 **TERMINAL 2: PIXTRAL CAPTION SERVICE**

**Purpose:** Generates captions and embeddings for uncaptioned frames

```bash
# Copy and paste these commands:
cd /Users/ramnareshsingh/ai_box_code
source env/bin/activate
cd ai-box-prod/services/pixtral_surveillance

# Option A: Real VLLM mode (requires GPU or strong CPU - slower startup)
python3 pixtral_worker_vllm.py --continuous

# Option B: Mock mode (faster, good for testing)
python3 pixtral_worker_vllm.py --continuous --mock
```

**Expected Output (VLLM mode):**
```
[INFO] Initializing Pixtral VLLM model...
[INFO] ✅ VLLM Pixtral and embeddings models initialized successfully
[INFO] Starting continuous captioning every 60 seconds...
[INFO] Processing camera: CAM001
[INFO] Found 15 frame paths for CAM001
[INFO] Processing frames with real Pixtral model...
[INFO] Updated 15 frames with captions and embeddings
```

**Expected Output (Mock mode):**
```
[INFO] Running in mock mode for development/testing
[INFO] ✅ Embeddings model initialized successfully
[INFO] Starting continuous captioning every 60 seconds...
[INFO] Processing camera: CAM001
[INFO] Found 15 frame paths for CAM001
[INFO] Processing frames with mock Pixtral model...
[INFO] Updated 15 frames with captions and embeddings
```

**What it does:**
- Gets 15 uncaptioned frames per camera from child tables
- Sends frame paths to Pixtral model (real VLLM or mock)
- Generates captions, embeddings, and analysis
- Updates `camera_frame_master` with results
- Updates `pixtral_state.json` to track progress

---

## 🔍 **TERMINAL 3: SEARCH API SERVICE**

**Purpose:** Provides search API endpoints with session-based filtering

```bash
# Copy and paste these commands:
cd /Users/ramnareshsingh/ai_box_code
source env/bin/activate
cd ai-box-prod/services/pixtral_surveillance
python3 semantic_search_api.py
```

**Expected Output:**
```
[INFO] ✅ Embedding model initialized successfully
[INFO] Semantic Search Service initialized successfully
[INFO] Session storage tables initialized successfully
[INFO] Session-Based Search Service initialized successfully
 * Running on http://127.0.0.1:5000
 * Debug mode: off

Available endpoints:
  GET  /health
  POST /search/session
  GET  /search/session/<session_id>/info
  DELETE /search/session/<session_id>/clear

🔍 Semantic Search API is ready!
📋 Session-based progressive filtering enabled
🚀 Ready to handle search requests!
```

**What it does:**
- Provides REST API endpoints for search functionality
- Handles session-based progressive filtering
- Returns results in your specified output format
- Serves on `http://localhost:5000`

---

## 🧪 **TERMINAL 4: TESTING & USAGE** (Optional)

**Purpose:** Test the system and interact with it

```bash
# Copy and paste these commands:
cd /Users/ramnareshsingh/ai_box_code
source env/bin/activate
cd ai-box-prod/services/pixtral_surveillance
```

### **Test Complete System:**
```bash
python3 quick_system_verification.py
```

**Expected Output:**
```
🎉 SYSTEM VERIFICATION SUCCESSFUL!
✅ All your requirements are implemented and working
Steps Passed: 6/6
Success Rate: 100.0%
```

### **Test Search Function:**
```bash
python3 user_search_function.py
```

**Expected Output:**
```
🔍 Testing: 'find a girl in blue dress'
✅ Found 1 results above 50.0% confidence
📊 Top result: Frame ID: frame_CAM001_*, Match: 54.4%
```

### **Test API Endpoints:**
```bash
# Health check
curl http://localhost:5000/health

# Search with session
curl -X POST http://localhost:5000/search/session \
  -H 'Content-Type: application/json' \
  -d '{"text": "find a girl in blue dress", "session_id": "test123"}'

# Get session info
curl http://localhost:5000/search/session/test123/info
```

---

## 💻 **USE IN YOUR PYTHON CODE**

```python
from user_search_function import UserSearchFunction

# Initialize with 50% confidence threshold (your requirement)
search_function = UserSearchFunction(confidence_threshold=0.5)

# Regular search
results = search_function.search_surveillance_footage(
    "find a girl in blue dress"
)

# Session-based progressive filtering (your Step 4 requirement)
results = search_function.search_surveillance_footage(
    "blue dress", 
    session_id="user_session_123"
)

# Get results with all required fields
enhanced_results = search_function.get_search_results_with_details(
    "person with weapon",
    session_id="session_456"
)

# Print results in your required format
video_response = enhanced_results['video_search_response']
print(f"Found {len(video_response['results'])} results")

for result in video_response['results']:
    print(f"Frame ID: {result['frame_id']}")
    print(f"Clip ID: {result['clip_id']}")
    print(f"Caption: {result['caption']}")
    print(f"Match: {result['match_percentage']:.1f}%")
```

---

## 📊 **ADD NEW DATA FOR PROCESSING**

To test with new data, add JSON files to these folders:

```bash
# Face recognition JSONs
cp your_fr_file.json data/fr/

# License plate recognition JSONs  
cp your_lpr_file.json data/lpr-cto/

# Weapon detection JSONs
cp your_weapon_file.json data/prison-ai/
```

**The system will automatically:**
1. **Terminal 1** detects and ingests the JSON files
2. **Terminal 2** generates captions for new frames
3. **Terminal 3** makes them searchable via API

---

## 🎯 **YOUR OUTPUT FORMAT**

The system returns exactly the format you specified:

```json
{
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

## 🔧 **SYSTEM MONITORING**

**Check if everything is working:**

```bash
# Check database records
python3 -c "
from postgres_helper import get_surveillance_db
db = get_surveillance_db()
with db.get_connection() as conn:
    with conn.cursor() as cur:
        cur.execute('SELECT COUNT(*) FROM camera_frame_master')
        master = cur.fetchone()[0]
        cur.execute('SELECT COUNT(*) FROM camera_frame_master WHERE caption IS NOT NULL')
        captioned = cur.fetchone()[0]
        print(f'Total frames: {master}')
        print(f'Captioned: {captioned}')
"

# Check state files
cat state.json
cat pixtral_state.json

# Test API health
curl http://localhost:5000/health
```

---

## 🚨 **IF SOMETHING GOES WRONG**

**1. Database Issues:**
```bash
# Check if PostgreSQL is running
brew services list | grep postgres  # macOS
sudo systemctl status postgresql     # Linux

# Test connection
python3 setup_postgres.py
```

**2. VLLM Not Loading:**
```bash
# Use mock mode instead
python3 pixtral_worker_vllm.py --continuous --mock
```

**3. Port 5000 Already Used:**
```bash
# Find what's using port 5000
sudo lsof -i :5000
# Kill the process or change port in semantic_search_api.py
```

**4. No Search Results:**
```bash
# Make sure you have captions
python3 -c "
from postgres_helper import get_surveillance_db
db = get_surveillance_db()
with db.get_connection() as conn:
    with conn.cursor() as cur:
        cur.execute('SELECT COUNT(*) FROM camera_frame_master WHERE caption IS NOT NULL AND caption_embedding IS NOT NULL')
        print(f'Searchable frames: {cur.fetchone()[0]}')
"
```

---

## ✅ **SUCCESS INDICATORS**

**Your system is working when you see:**

1. **Terminal 1:** `[INFO] Processing folder: data/*` (scanning for JSON files)
2. **Terminal 2:** `[INFO] Updated X frames with captions` (generating captions) 
3. **Terminal 3:** `Running on http://127.0.0.1:5000` (API server ready)
4. **API calls return results** above 50% confidence
5. **Database record counts increasing** (frames, captions, embeddings)
6. **State files updating** with new timestamps

---

## 🎉 **YOUR SYSTEM IS PRODUCTION-READY!**

**All 6 requirements implemented:**
- ✅ JSON ingestion → Child & Master tables
- ✅ 15 frame paths per camera → Pixtral → Embeddings  
- ✅ User prompt → Search API → >50% confidence results
- ✅ Session ID storage → Progressive filtering
- ✅ End-to-end integration testing
- ✅ State management → No duplicate processing

**Start the 3 terminals above and your surveillance system will be running!** 🚀
