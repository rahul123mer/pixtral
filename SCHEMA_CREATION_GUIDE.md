# 🗄️ Surveillance Database Schema Creation Guide

This guide shows you how to create the complete surveillance database schema using a single Python script.

## 📋 Quick Start

### Option 1: Using Environment Variables (Recommended)

```bash
# 1. Set your database credentials
export POSTGRES_HOST="localhost"
export POSTGRES_PORT="5432" 
export POSTGRES_USER="aibox_user"
export POSTGRES_PASSWORD="your_password"
export POSTGRES_DB="surveillance"

# 2. Run the schema creator
python3 create_schema_complete.py
```

### Option 2: Using Command Line Arguments

```bash
python3 create_schema_complete.py \
  --host localhost \
  --port 5432 \
  --database surveillance \
  --user aibox_user \
  --password your_password
```

### Option 3: Mixed Approach (Environment + Arguments)

```bash
# Set password in environment for security
export POSTGRES_PASSWORD="your_password"

# Use arguments for other settings
python3 create_schema_complete.py --host myserver --database mydb
```

## 🔧 Prerequisites

1. **Python 3.6+** with `psycopg2` installed
2. **PostgreSQL server** running and accessible
3. **Database credentials** with CREATE permissions

## 📦 Install Dependencies

```bash
# Install psycopg2
pip install psycopg2-binary

# Or if using requirements.txt
pip install -r requirements.txt
```

## 🎯 What Gets Created

The script creates the complete surveillance database schema:

### 📊 **8 Tables**
- `camera_frame_master` - Main surveillance records
- `faces` - Face recognition data  
- `lpr` - License plate recognition data
- `weapons` - Weapon detection data
- `objects` - Object detection data
- `processing_status` - System state management
- `search_sessions` - User search sessions
- `session_results` - Session search results

### 🔗 **6 Foreign Keys**
- Master table links to all child tables
- Session results linked to sessions and frames
- Proper CASCADE/SET NULL policies

### ⚡ **20+ Performance Indexes**
- Primary key lookups (frame_id, camera_id)
- Foreign key performance
- Search optimization (captions, embeddings)
- Session management
- Timestamp-based queries

### 🔄 **7 Automatic Triggers**
- Auto-update `updated_at` timestamps
- Maintains data consistency

### 👀 **2 Useful Views**
- `surveillance_complete` - Complete joined data
- `session_summary` - Session analytics

### 📝 **Initial Data**
- Processing status records for system state

## ✅ Success Output

When successful, you'll see:

```
🎉 SCHEMA CREATION SUCCESSFUL!
==============================
✅ Tables: 8/8
✅ Foreign keys: 6/6  
✅ Triggers: 7/7
✅ Views: 2/2
✅ Indexes: 25+ created

✅ Surveillance database schema is ready for:
  📥 JSON ingestion with Azure upload
  🎨 Enhanced Pixtral caption processing
  🔍 Semantic search with embeddings
  📋 Session-based progressive filtering
  🤖 Agent Sam API integration
  🚀 Production deployment
```

## 🐛 Troubleshooting

### Connection Issues

```bash
❌ Database connection failed: FATAL: password authentication failed
```

**Solutions:**
- Check password: `echo $POSTGRES_PASSWORD`
- Verify user exists: `psql -U postgres -c "\du"`
- Check pg_hba.conf authentication method

### Permission Issues

```bash
❌ SQL execution failed: ERROR: permission denied to create extension
```

**Solutions:**
- Use superuser account or user with CREATE privileges
- Grant necessary permissions: `GRANT CREATE ON DATABASE surveillance TO aibox_user;`

### Missing Dependencies

```bash
❌ ModuleNotFoundError: No module named 'psycopg2'
```

**Solution:**
```bash
pip install psycopg2-binary
```

## 🔄 Re-running the Script

The script is **idempotent** - you can run it multiple times safely:

- Uses `CREATE TABLE IF NOT EXISTS`
- Uses `CREATE INDEX IF NOT EXISTS` 
- Uses `ADD CONSTRAINT IF NOT EXISTS`
- Drops and recreates triggers to avoid conflicts

## 🔐 Security Best Practices

1. **Never put passwords in command line:**
   ```bash
   # ❌ BAD - password visible in process list
   python3 create_schema_complete.py --password mypassword
   
   # ✅ GOOD - password in environment
   export POSTGRES_PASSWORD="mypassword"
   python3 create_schema_complete.py
   ```

2. **Use .env file for development:**
   ```bash
   # Create .env file
   echo "POSTGRES_PASSWORD=mypassword" >> .env
   
   # Load environment (if using python-dotenv)
   source .env  # or use python-dotenv in your app
   ```

## 🚀 Next Steps

After schema creation:

1. **Configure application `.env`:**
   ```bash
   cp .env.example .env
   # Edit database credentials
   ```

2. **Start services:**
   ```bash
   # JSON ingestion
   python3 main.py --continuous
   
   # Pixtral worker  
   python3 pixtral_worker_enhanced.py
   
   # Agent API
   python3 agent_api_endpoint_optimized.py
   ```

3. **Test the system:**
   ```bash
   # Test ingestion
   python3 end_to_end_system_test.py
   
   # Test search
   curl -X POST http://localhost:5001/agent/search \
        -H "Content-Type: application/json" \
        -d '{"inputs": {"text": "find a girl in red shirt"}, "variables": {}}'
   ```

## 📞 Support

If you encounter issues:

1. Check the **troubleshooting section** above
2. Verify your **PostgreSQL version** (9.5+ required)
3. Test **database connectivity** manually with `psql`
4. Check **logs** for detailed error messages

---

✅ **Your surveillance database schema is now ready for production!**
