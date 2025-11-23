# 🗄️ Session-Based Search Database Structure

## 📊 **ANSWER TO YOUR QUESTION**

**Q:** "In which database table we are storing session id and output of first query so second prompt came for the same session id then need to filter on same output which we persist on the database?"

**A:** We use **TWO PostgreSQL tables** for session-based search:

---

## 🗄️ **DATABASE TABLES**

### **1️⃣ TABLE: `search_sessions` (Session Metadata)**

Stores session information and metadata:

```sql
CREATE TABLE search_sessions (
    session_id VARCHAR(255) PRIMARY KEY,           -- Session identifier
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, -- When session started
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, -- Last update time
    query_count INTEGER DEFAULT 0,                 -- Number of queries in session
    last_query TEXT,                              -- Most recent query text
    total_results INTEGER DEFAULT 0,              -- Current result count
    session_data JSONB                            -- Additional session metadata
);
```

**Purpose:** Tracks session state and query history

**Example Data:**
```
session_id: "dbweFBARFKVSNDKBAKDNVA"
query_count: 2
last_query: "blue dress"  
total_results: 5
session_data: {"last_search_type": "session_filter", "filter_query": "blue dress"}
```

### **2️⃣ TABLE: `session_results` (Stored Search Results)**

Stores the actual search results from the first query:

```sql
CREATE TABLE session_results (
    id SERIAL PRIMARY KEY,                         -- Unique result ID
    session_id VARCHAR(255) REFERENCES search_sessions(session_id), -- Foreign key to session
    frame_id VARCHAR(255),                        -- Frame identifier from surveillance data
    result_data JSONB,                           -- Complete search result (caption, paths, etc.)
    relevance_score FLOAT,                       -- Original search relevance score
    is_active BOOLEAN DEFAULT true,              -- Result active flag
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP -- When result was stored
);
```

**Purpose:** Stores complete search results for filtering

**Example Data:**
```
session_id: "dbweFBARFKVSNDKBAKDNVA"
frame_id: "frame_CAM001_123456_001"
result_data: {
    "frame_id": "frame_CAM001_123456_001",
    "caption": "A young girl wearing a blue dress walking through hallway", 
    "frame_path": "/path/to/frame.jpg",
    "clip_path": "/path/to/clip.mp4",
    "confidence_score": 0.75,
    "camera_id": "CAM001"
}
relevance_score: 0.75
```

---

## 🔄 **DATA FLOW PROCESS**

### **📊 First Query (Database Search & Store):**

```
1. User Query: "surveillance footage" + session_id: "user123"
   ↓
2. Search entire camera_frame_master table (semantic search)
   ↓  
3. Find 50 matching results
   ↓
4. INSERT into search_sessions:
   - session_id: "user123"
   - query_count: 1
   - last_query: "surveillance footage"
   - total_results: 50
   ↓
5. INSERT 50 rows into session_results:
   - Each result as complete JSONB data
   - Linked to session_id: "user123"
   ↓
6. Return 50 results to user
```

### **📊 Second Query (Filter Stored Results):**

```
1. User Query: "blue dress" + session_id: "user123" (SAME SESSION)
   ↓
2. SELECT from session_results WHERE session_id = "user123"
   ↓
3. Load 50 stored results from database
   ↓
4. For each stored result:
   - Generate embedding for "blue dress"
   - Generate embedding for stored caption
   - Calculate semantic similarity
   ↓
5. Filter results above 60% confidence threshold
   ↓
6. Find 5 matching results from the 50 stored
   ↓
7. UPDATE search_sessions:
   - query_count: 2
   - last_query: "blue dress" 
   - total_results: 5
   ↓
8. Return 5 filtered results to user
```

### **📊 Third Query (Further Filtering):**

```
1. User Query: "walking" + session_id: "user123" (SAME SESSION)
   ↓
2. SELECT from session_results WHERE session_id = "user123"
   ↓
3. Load same 50 original stored results
   ↓
4. Filter using "walking" semantic similarity
   ↓
5. Find 2 matching results from original 50
   ↓
6. UPDATE search_sessions and return 2 results
```

---

## 🎯 **KEY DATABASE OPERATIONS**

### **First Query Operations:**
```sql
-- 1. Search surveillance database
SELECT * FROM camera_frame_master WHERE caption IS NOT NULL;

-- 2. Store session metadata  
INSERT INTO search_sessions (session_id, query_count, last_query, total_results)
VALUES ('user123', 1, 'surveillance footage', 50);

-- 3. Store all search results
INSERT INTO session_results (session_id, frame_id, result_data, relevance_score)
VALUES ('user123', 'frame_001', '{"caption": "...", "frame_path": "..."}', 0.75);
-- Repeat for all 50 results
```

### **Subsequent Query Operations:**
```sql
-- 1. Load stored session results (NO surveillance table search)
SELECT frame_id, result_data, relevance_score 
FROM session_results 
WHERE session_id = 'user123' AND is_active = true;

-- 2. Update session metadata
UPDATE search_sessions 
SET query_count = query_count + 1,
    last_query = 'blue dress',
    total_results = 5,
    updated_at = CURRENT_TIMESTAMP
WHERE session_id = 'user123';
```

---

## 🔍 **FILTERING LOGIC**

### **How Second Query Filters First Query Results:**

1. **Load Stored Results:** Get all results from `session_results` table for the session
2. **Semantic Comparison:** For each stored result:
   - Extract caption from stored `result_data`
   - Generate embedding for new query ("blue dress")  
   - Generate embedding for stored caption
   - Calculate cosine similarity score
3. **Apply Threshold:** Keep only results above 60% confidence
4. **Return Filtered:** Return matching results in same API format

### **Code Flow:**
```python
# Load stored results
stored_results = get_session_results(session_id)  # From session_results table

# Filter using new query
for result in stored_results:
    caption = result['caption']  # From stored result_data
    similarity = calculate_similarity(new_query_embedding, caption_embedding)
    
    if similarity >= 0.6:  # 60% threshold
        filtered_results.append(result)

return filtered_results  # Same API format
```

---

## 📊 **PERFORMANCE BENEFITS**

### **Why This Approach Is Efficient:**

1. **First Query:** 
   - Searches entire `camera_frame_master` table (54 captions)
   - Stores results in `session_results` table
   - Time: ~200ms for full database search

2. **Second Query:**
   - **NO database search** of surveillance tables
   - Only loads stored results from `session_results` table
   - Filters in memory using semantic similarity
   - Time: ~50ms for filtering stored results

3. **Subsequent Queries:**
   - Continue filtering same stored results
   - No additional database load
   - Progressive refinement of original results

---

## 🎯 **SUMMARY**

### **Tables Used:**
- **`search_sessions`** → Session metadata and state tracking
- **`session_results`** → Complete first query results storage

### **Data Flow:**
1. **First query** → Search `camera_frame_master` → Store in `session_results`
2. **Same session ID** → Load from `session_results` → Filter → Return
3. **New session ID** → Fresh search → New storage

### **Key Benefits:**
- **Fast subsequent queries** (no database search)
- **Progressive filtering** of original results  
- **Session isolation** (multiple users supported)
- **Complete result persistence** (full JSONB storage)

**🏆 This provides exactly the session-based progressive filtering you requested!** 🎯
