# Pixtral Surveillance System

A complete end-to-end Python system that continuously ingests JSON files from AI camera pipelines (Face Recognition, LPR, and Weapon Detection), stores them in a relational database, and generates Pixtral captions for camera frames.

## 🎯 Overview

The system consists of two main components:

1. **Polling Service** (`main.py`) - Continuously scans folders for new JSON files and ingests them into the database
2. **Pixtral Worker** (`pixtral_worker.py`) - Generates AI captions for uncaptioned surveillance frames

## 🏗️ Architecture

```
📁 Surveillance Folders
├── /data/fr/          → Face Recognition JSONs
├── /data/lpr-cto/     → License Plate Recognition JSONs  
└── /data/prison-ai/   → Weapon Detection JSONs
                ↓
🔄 Polling Service (main.py)
                ↓
🗄️ SQLite Database
├── camera_frame_master  (master table)
├── faces               (FR detections)
├── weapons            (weapon detections)
└── lpr                (LPR detections)
                ↓
🤖 Pixtral Worker (pixtral_worker.py)
                ↓
📝 AI-Generated Captions
```

## 📊 Database Schema

### Master Table: `camera_frame_master`
- `PKID` (Primary Key)
- `Camera_ID` (Camera identifier)  
- `Frame_ID` (Unique frame GUID)
- `TimeStamp` (Frame timestamp)
- `Caption` (Pixtral generated caption)
- `Behavior` (Future use)

### Child Tables:
- **`faces`** - Face recognition results
- **`weapons`** - Weapon detection results  
- **`lpr`** - License plate recognition results

## 🚀 Quick Start

### 1. Setup Environment

```bash
# Install dependencies
pip install -r requirements.txt

# Setup database
python db_setup.py

# (Optional) Add sample data
python db_setup.py --sample
```

### 2. Configure System

Edit `config.yaml` to set your folder paths:

```yaml
folders:
  fr: "/path/to/your/fr/data"
  lpr: "/path/to/your/lpr-cto/data"  
  weapon: "/path/to/your/prison-ai/data"

database:
  type: "sqlite"
  path: "surveillance.db"

pixtral:
  batch_size: 15
  context_prompt: "Describe what is happening in this surveillance frame."
```

### 3. Run Services

```bash
# Start polling service (continuous)
python main.py

# Start Pixtral worker (continuous)
python pixtral_worker.py --continuous

# Or run single cycles for testing
python main.py --once
python pixtral_worker.py --once
```

## 📁 File Structure

```
pixtral_surveillance/
├── config.yaml              # Main configuration
├── models.py                 # SQLAlchemy database models
├── db_setup.py              # Database initialization
├── main.py                  # Polling service
├── pixtral_worker.py        # Pixtral captioning worker
├── state_manager.py         # State management utilities
├── requirements.txt         # Python dependencies
├── README.md               # This file
└── examples/
    ├── data/               # Example JSON files
    │   ├── fr/
    │   ├── lpr-cto/
    │   └── prison-ai/
    ├── state.json          # Example polling state
    └── pixtral_state.json  # Example Pixtral state
```

## 🔧 Configuration Options

### Polling Settings
```yaml
polling:
  interval_seconds: 10        # Scan frequency
  max_files_per_scan: 100     # Batch processing limit
  state_file: "state.json"    # Progress tracking
```

### Pixtral Settings
```yaml
pixtral:
  batch_size: 15              # Frames per API call
  enabled: true               # Enable/disable captioning
  state_file: "pixtral_state.json"
```

### Error Handling
```yaml
error_handling:
  continue_on_json_error: true
  max_consecutive_errors: 5
  error_backoff_seconds: 60
```

## 📝 Example JSON Format

### Face Recognition (`/data/fr/`)
```json
{
  "camera_id": "CAM01",
  "frame_id": "frame_2025_10_27_10_30_15_001",
  "timestamp": "2025-10-27T10:30:15Z",
  "detection_type": "face_recognition",
  "detections": [
    {
      "face_id": "PERSON_12345",
      "confidence": 0.92,
      "frame_path": "/data/frames/CAM01/frame.jpg",
      "clip_path": "/data/clips/CAM01/clip.mp4"
    }
  ]
}
```

### License Plate Recognition (`/data/lpr-cto/`)
```json
{
  "camera_id": "CAM02",
  "frame_id": "frame_2025_10_27_10_32_20_002",
  "timestamp": "2025-10-27T10:32:20Z",
  "detection_type": "license_plate_recognition",
  "detections": [
    {
      "plate_number": "ABC123",
      "status": "matched",
      "confidence": 0.95,
      "frame_path": "/data/frames/CAM02/frame.jpg"
    }
  ]
}
```

### Weapon Detection (`/data/prison-ai/`)
```json
{
  "camera_id": "CAM03",
  "frame_id": "frame_2025_10_27_10_35_45_003",
  "timestamp": "2025-10-27T10:35:45Z",
  "detection_type": "weapon_detection",
  "detections": [
    {
      "weapon_type": "knife",
      "confidence": 0.87,
      "threat_level": "high",
      "frame_path": "/data/frames/CAM03/frame.jpg"
    }
  ]
}
```

## 🔄 State Management

The system uses two state files to ensure idempotent operation:

### `state.json` (Polling Service)
```json
{
  "fr": "2025-10-27T10_30_15_CAM01.json",
  "lpr": "2025-10-27T10_32_20_CAM02.json", 
  "weapon": "2025-10-27T10_35_45_CAM03.json"
}
```

### `pixtral_state.json` (Captioning Service)
```json
{
  "CAM01": 125,
  "CAM02": 98,
  "CAM03": 156
}
```

## 🛠️ Command Line Usage

### Database Management
```bash
# Initialize database
python db_setup.py

# Reset database
python db_setup.py --reset

# Add sample data
python db_setup.py --sample

# Query data
python db_setup.py --query
```

### Polling Service
```bash
# Continuous polling
python main.py

# Single poll cycle
python main.py --once

# Check status
python main.py --status
```

### Pixtral Worker
```bash
# Continuous captioning (5-minute intervals)
python pixtral_worker.py --continuous

# Single captioning cycle
python pixtral_worker.py --once

# Custom interval (10 minutes)
python pixtral_worker.py --continuous --interval 10

# Check status
python pixtral_worker.py --status
```

## 📊 Monitoring & Logs

The system generates detailed logs showing:

```
[INFO] [FR] Processed 2025-10-27T10_30_15_CAM01.json: 2 detections, frame PKID: 45
[INFO] [LPR] Processed 2025-10-27T10_32_20_CAM02.json: 1 detections, frame PKID: 46  
[INFO] [PIXTRAL] CAM01: 15 frames captioned in 3.2 seconds
[INFO] Poll cycle #12 completed: FR=2, LPR=1, Weapon=0 files processed
```

## 🔐 Production Considerations

### Database Migration
```yaml
# Switch to PostgreSQL in config.yaml
database:
  type: "postgresql"
  host: "localhost"
  port: 5432
  user: "surveillance_user"
  password: "secure_password"
  database: "surveillance_db"
```

### Real Pixtral API
```yaml
# Disable mock mode in config.yaml
development:
  mock_pixtral: false

# Set environment variables
export PIXTRAL_API_KEY="your-api-key"
export PIXTRAL_API_URL="https://api.mistral.ai/v1/chat/completions"
```

### Performance Tuning
```yaml
performance:
  db_pool_size: 20
  batch_insert_size: 100
  
pixtral:
  batch_size: 30  # Increase for better throughput
```

## 🐛 Troubleshooting

### Common Issues

1. **Files not being processed**
   - Check folder paths in config.yaml
   - Verify JSON format matches expected schema
   - Check state.json for last processed files

2. **Database errors**
   - Ensure database file is writable
   - Check for schema mismatches
   - Try resetting database: `python db_setup.py --reset`

3. **Pixtral captioning not working**
   - Verify frame paths exist in database
   - Check pixtral_state.json
   - Enable debug logging in config.yaml

### Debug Mode
```yaml
logging:
  level: "DEBUG"

development:
  debug_json_parsing: true
```

## 📈 Scaling

The system is designed to scale horizontally:

- **Multiple Pollers**: Run polling service on different machines for different cameras
- **Distributed Captioning**: Run Pixtral workers on GPU-enabled machines
- **Database Sharding**: Partition by camera_id for large deployments

## 🤝 Contributing

1. Follow the existing code structure
2. Add tests for new functionality
3. Update documentation
4. Ensure backward compatibility

## 📄 License

This project is part of the AI Box production system.

---

**Need Help?** Check the logs, review the configuration, or run with `--status` flags to diagnose issues.
