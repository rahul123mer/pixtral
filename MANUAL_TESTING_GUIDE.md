# 🧪 **MANUAL TESTING GUIDE - PIXTRAL SURVEILLANCE SYSTEM**

## **Complete End-to-End Testing Instructions**

This guide shows you how to **manually test every component** of your Pixtral surveillance system to verify it's working correctly.

---

## 📋 **WHAT THE COMPLETE SYSTEM TESTS:**

### **🎯 7 Core Components to Test:**
1. **JSON Ingestion** → Database parent/child tables
2. **Pixtral Captioning** → AI image processing  
3. **Semantic Search** → >50% confidence results
4. **Session Filtering** → Progressive filtering performance
5. **Agent API** → External integration endpoints
6. **Azure Integration** → File upload capabilities
7. **State Management** → Duplicate prevention

---

## 🚀 **AUTOMATED TESTING (RECOMMENDED)**

### **Run Complete Automated Test:**
```bash
cd /home/tjadmin/rohit/ai-box-prod/services/pixtral_surveillance

# Setup database first (if needed)
sudo ./complete_end_to_end_setup.sh

# Run comprehensive end-to-end test
source venv/bin/activate
python3 test_complete_end_to_end_system.py
```

**Expected Output:**
```
🚀 STARTING COMPLETE END-TO-END PIXTRAL SURVEILLANCE SYSTEM TEST
===============================================================================
🗄️ TEST 1: DATABASE SETUP & CONNECTION
✅ PostgreSQL Connected: PostgreSQL 14.x...
📊 Database Tables Found: 4
   ✅ camera_frame_master
   ✅ faces
   ✅ weapons
   ✅ lpr

📄 TEST 2: JSON INGESTION → DATABASE TABLES  
📄 Processing test JSON: data/fr/2025-11-02T13_50_51Z_schools-watchlist-1-Gary.json
📊 Database Changes:
   Master frames: 0 → 1 (+1)
   Face records: 0 → 1 (+1)
🔗 Foreign Key Relationship:
   Master Frame ID: 2e8190cb-0ac2-44f1-9516-7370a5fdbb8e
   Faces FK: 1
   Relationship Valid: True

🤖 TEST 3: PIXTRAL CAPTIONING → DATABASE UPDATES
📊 Caption Status:
   Uncaptioned frames: 1
   Already captioned: 0
🔄 Processing Pixtral captioning batch...
📊 Captioning Results:
   Captioned frames: 0 → 1 (+1)
   Frames with embeddings: 1

... [continues for all 7 tests] ...

📊 COMPLETE END-TO-END SYSTEM TEST REPORT
🎯 TEST SUMMARY:
   Total Tests: 7
   Passed: 7
   Failed: 0  
   Success Rate: 100.0%
🎉 OVERALL RESULT: SYSTEM READY FOR PRODUCTION!
```

---

## 🔧 **MANUAL STEP-BY-STEP TESTING**

### **STEP 1: Database Setup & Verification**
```bash
# Test database connection
python3 setup_database_complete.py --test

# Check database contents
python3 -c "
from postgres_helper import get_surveillance_db
db = get_surveillance_db()
with db.get_connection() as conn:
    with conn.cursor() as cur:
        cur.execute('SELECT COUNT(*) FROM camera_frame_master')
        print(f'Master frames: {cur.fetchone()[0]}')
        cur.execute('SELECT COUNT(*) FROM faces')  
        print(f'Face records: {cur.fetchone()[0]}')
"
```

### **STEP 2: JSON Ingestion Testing**
```bash
# Test single JSON file processing
python3 -c "
from main import SurveillancePoller
poller = SurveillancePoller()
result = poller.process_single_file('data/fr/2025-11-02T13_50_51Z_schools-watchlist-1-Gary.json', 'fr')
print(f'JSON processing result: {result}')
"

# Verify data was inserted
python3 -c "
from postgres_helper import get_surveillance_db
db = get_surveillance_db()  
with db.get_connection() as conn:
    with conn.cursor() as cur:
        cur.execute('''
            SELECT cfm.camera_id, cfm.frame_id, f.face_id, f.conf_interval
            FROM camera_frame_master cfm
            LEFT JOIN faces f ON cfm.faces_fk = f.pkid
            WHERE cfm.camera_id = 'schools-watchlist-1-Gary'
        ''')
        for row in cur.fetchall():
            print(f'Camera: {row[0]}, Frame: {row[1][:20]}..., Face: {row[2]}, Confidence: {row[3]}')
"
```

### **STEP 3: Pixtral Captioning Testing**
```bash
# Test Pixtral worker (mock mode)
python3 -c "
from pixtral_worker import PixtralWorker
worker = PixtralWorker(mock_mode=True)
result = worker.process_batch()
print(f'Pixtral processing result: {result}')
"

# Check generated captions
python3 -c "
from postgres_helper import get_surveillance_db
db = get_surveillance_db()
with db.get_connection() as conn:
    with conn.cursor() as cur:
        cur.execute('''
            SELECT camera_id, frame_id, caption, 
                   CASE WHEN caption_embedding IS NOT NULL THEN 'YES' ELSE 'NO' END
            FROM camera_frame_master 
            WHERE caption IS NOT NULL
            LIMIT 3
        ''')
        for row in cur.fetchall():
            print(f'Camera: {row[0]}')
            print(f'Caption: {row[2][:100]}...')  
            print(f'Has Embedding: {row[3]}')
            print('---')
"
```

### **STEP 4: Semantic Search Testing**
```bash
# Test semantic search with different queries
python3 -c "
from semantic_search_service import SemanticSearchService
search = SemanticSearchService(confidence_threshold=0.5)

queries = [
    'person in surveillance frame',
    'unknown individual detected',
    'security camera footage'
]

for query in queries:
    print(f'Query: {query}')
    results = search.search(prompt=query, max_results=3, confidence_threshold=0.5)
    print(f'Results: {len(results)}')
    if results:
        print(f'Top result confidence: {results[0].get(\"confidence\", 0):.3f}')
        print(f'Caption: {results[0].get(\"caption\", \"N/A\")[:80]}...')
    print('---')
"
```

### **STEP 5: Session-Based Search Testing**
```bash
# Test session-based progressive filtering
python3 -c "
from session_based_search_service import SessionBasedSearchService
import time

session_search = SessionBasedSearchService()
session_id = 'manual_test_session'

# First query - searches database
print('First query (database search):')
start = time.time()
result1 = session_search.session_search('person detection', session_id, top_k=5)
duration1 = time.time() - start
count1 = len(result1.get('video_search_response', {}).get('results', []))
print(f'Duration: {duration1:.3f}s, Results: {count1}')

# Second query - filters session results  
print('Second query (session filtering):')
start = time.time()
result2 = session_search.session_search('unknown person', session_id, top_k=3)
duration2 = time.time() - start
count2 = len(result2.get('video_search_response', {}).get('results', []))
print(f'Duration: {duration2:.3f}s, Results: {count2}')

if duration1 > 0 and duration2 > 0:
    improvement = duration1 / duration2
    print(f'Performance improvement: {improvement:.1f}x faster')
"
```

### **STEP 6: Agent API Testing** 
```bash
# Test Agent API health (if running)
curl -X GET http://localhost:5001/health

# Test Agent API search endpoint
curl -X POST http://localhost:5001/agent/search \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "manual_test_123",
    "inputs": {
      "text": "find person in surveillance footage"
    },
    "variables": {
      "location": "",
      "date": null
    },
    "Vertical": "School"
  }'
```

### **STEP 7: State Management Testing**
```bash
# Check state files
cat state.json
cat pixtral_state.json

# Test duplicate prevention by processing same file twice
python3 -c "
from main import SurveillancePoller
from postgres_helper import get_surveillance_db

# Get initial count
db = get_surveillance_db()
with db.get_connection() as conn:
    with conn.cursor() as cur:
        cur.execute('SELECT COUNT(*) FROM camera_frame_master')
        initial = cur.fetchone()[0]

# Process same file twice
poller = SurveillancePoller()
result1 = poller.process_single_file('data/fr/2025-11-02T13_50_51Z_schools-watchlist-1-Gary.json', 'fr')
result2 = poller.process_single_file('data/fr/2025-11-02T13_50_51Z_schools-watchlist-1-Gary.json', 'fr')

# Check final count
with db.get_connection() as conn:
    with conn.cursor() as cur:
        cur.execute('SELECT COUNT(*) FROM camera_frame_master')
        final = cur.fetchone()[0]

print(f'Initial: {initial}, Final: {final}, Difference: {final-initial}')
print(f'Duplicate prevention working: {final-initial <= 1}')
"
```

---

## 🏃 **RUNNING FULL SYSTEM (3 SERVICES)**

### **Terminal 1 - JSON Polling Service:**
```bash
cd /home/tjadmin/rohit/ai-box-prod/services/pixtral_surveillance
source venv/bin/activate
python3 main.py --continuous
```

### **Terminal 2 - Pixtral Captioning Service:**
```bash
cd /home/tjadmin/rohit/ai-box-prod/services/pixtral_surveillance
source venv/bin/activate  
python3 pixtral_worker.py --continuous --mock
```

### **Terminal 3 - Agent API Service:**
```bash
cd /home/tjadmin/rohit/ai-box-prod/services/pixtral_surveillance
source venv/bin/activate
python3 agent_api_endpoint_optimized.py
```

---

## 📊 **MONITORING & LOGS**

### **Check System Status:**
```bash
# View real-time logs
tail -f surveillance.log

# Check database statistics
python3 db_setup.py --stats

# Check service health
curl http://localhost:5001/health

# Monitor file processing
ls -la data/fr/
cat state.json
```

### **Expected Log Outputs:**
```
[INFO] Surveillance Poller initialized successfully
[INFO] Processing file: data/fr/2025-11-02T13_50_51Z_schools-watchlist-1-Gary.json
[INFO] Inserted master frame for camera: schools-watchlist-1-Gary
[INFO] Pixtral worker processed 1 frames for camera schools-watchlist-1-Gary
[INFO] Generated caption: "Surveillance frame showing an unknown person..."
```

---

## ✅ **SUCCESS CRITERIA**

**Your system is working correctly if:**

1. **✅ Database Connection** - All tables accessible, no connection errors
2. **✅ JSON Processing** - New records in parent/child tables with proper foreign keys
3. **✅ Pixtral Captions** - Generated captions and embeddings in database
4. **✅ Search Results** - Semantic search returns results >50% confidence
5. **✅ Session Performance** - Second queries significantly faster than first
6. **✅ API Responses** - Agent API returns proper JSON format
7. **✅ No Duplicates** - State files prevent duplicate processing

---

## 🎯 **TROUBLESHOOTING**

### **Common Issues:**
- **Database Connection:** Check PostgreSQL service and credentials
- **No JSON Processing:** Verify file paths and permissions
- **No Captions:** Check Pixtral worker logs and mock mode
- **API Errors:** Ensure services are running on correct ports
- **Duplicate Records:** Verify state file integrity

### **Quick Fixes:**
```bash
# Restart PostgreSQL
sudo systemctl restart postgresql

# Reset state files
rm state.json pixtral_state.json
python3 -c "from state_manager import create_initial_state_files; create_initial_state_files('state.json', 'pixtral_state.json')"

# Check service ports
netstat -tlnp | grep -E ':(5001|5432)'
```

---

## 🎉 **FINAL VERIFICATION**

Run the automated test and verify you get:
```
📊 COMPLETE END-TO-END SYSTEM TEST REPORT
🎯 TEST SUMMARY: Success Rate: 100.0%
🎉 OVERALL RESULT: SYSTEM READY FOR PRODUCTION!
```

**Your complete Pixtral surveillance system is now fully tested and operational!**
