-- Pixtral Surveillance PostgreSQL Schema (Simplified - No Vector Extension)
-- Compatible with standard PostgreSQL installations

-- Drop existing objects if they exist (for clean setup)
DO $$ 
BEGIN
    DROP TABLE IF EXISTS session_results CASCADE;
    DROP TABLE IF EXISTS search_sessions CASCADE;
    DROP TABLE IF EXISTS behavior_analysis CASCADE;
    DROP TABLE IF EXISTS system_config CASCADE;
    DROP TABLE IF EXISTS processing_status CASCADE;
    DROP TABLE IF EXISTS objects CASCADE;
    DROP TABLE IF EXISTS lpr CASCADE;
    DROP TABLE IF EXISTS weapons CASCADE;
    DROP TABLE IF EXISTS faces CASCADE;
    DROP TABLE IF EXISTS camera_frame_master CASCADE;
EXCEPTION 
    WHEN OTHERS THEN 
        NULL;
END $$;

-- UUID extension for generating UUIDs
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Camera Frame Master Table (Parent)
CREATE TABLE IF NOT EXISTS camera_frame_master (
    pkid SERIAL PRIMARY KEY,
    camera_id VARCHAR(50) NOT NULL,
    frame_id VARCHAR(255) NOT NULL UNIQUE,
    timestamp TIMESTAMP NOT NULL,
    faces_fk INTEGER,                   -- FK to faces.pkid
    weapons_fk INTEGER,                 -- FK to weapons.pkid  
    lpr_fk INTEGER,                     -- FK to lpr.pkid
    objects_fk INTEGER,                 -- FK to objects.pkid (future use)
    caption TEXT,                       -- Pixtral generated caption
    caption_embedding TEXT,             -- Embeddings for caption (stored as JSON string)
    pixtral_analysis JSONB,             -- Complete Pixtral JSON analysis
    behavior TEXT,                      -- Optional future use
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Faces Detection Table (Child)
CREATE TABLE IF NOT EXISTS faces (
    pkid SERIAL PRIMARY KEY,
    face_id VARCHAR(255),
    clip_id VARCHAR(255),
    frame_path TEXT,
    clip_path TEXT,
    confidence FLOAT,
    track_id VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Weapons Detection Table (Child)
CREATE TABLE IF NOT EXISTS weapons (
    pkid SERIAL PRIMARY KEY,
    weapon VARCHAR(255),
    clip_id VARCHAR(255),
    frame_path TEXT,
    clip_path TEXT,
    confidence FLOAT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- License Plate Recognition Table (Child)
CREATE TABLE IF NOT EXISTS lpr (
    pkid SERIAL PRIMARY KEY,
    plate_number VARCHAR(255),
    clip_id VARCHAR(255),
    frame_path TEXT,
    clip_path TEXT,
    confidence FLOAT,
    full_text TEXT,
    status VARCHAR(50),
    stop_words TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Objects Detection Table (Child - Future Use)
CREATE TABLE IF NOT EXISTS objects (
    pkid SERIAL PRIMARY KEY,
    object_type VARCHAR(255),
    clip_id VARCHAR(255),
    frame_path TEXT,
    clip_path TEXT,
    confidence FLOAT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Foreign Key Constraints
ALTER TABLE camera_frame_master 
DROP CONSTRAINT IF EXISTS camera_frame_master_faces_fk_fkey,
DROP CONSTRAINT IF EXISTS camera_frame_master_weapons_fk_fkey,
DROP CONSTRAINT IF EXISTS camera_frame_master_lpr_fk_fkey,
DROP CONSTRAINT IF EXISTS camera_frame_master_objects_fk_fkey;

ALTER TABLE camera_frame_master 
ADD CONSTRAINT camera_frame_master_faces_fk_fkey 
FOREIGN KEY (faces_fk) REFERENCES faces(pkid) ON DELETE SET NULL;

ALTER TABLE camera_frame_master 
ADD CONSTRAINT camera_frame_master_weapons_fk_fkey 
FOREIGN KEY (weapons_fk) REFERENCES weapons(pkid) ON DELETE SET NULL;

ALTER TABLE camera_frame_master 
ADD CONSTRAINT camera_frame_master_lpr_fk_fkey 
FOREIGN KEY (lpr_fk) REFERENCES lpr(pkid) ON DELETE SET NULL;

ALTER TABLE camera_frame_master 
ADD CONSTRAINT camera_frame_master_objects_fk_fkey 
FOREIGN KEY (objects_fk) REFERENCES objects(pkid) ON DELETE SET NULL;

-- Search Sessions Table (for session-based search)
CREATE TABLE IF NOT EXISTS search_sessions (
    session_id VARCHAR(255) PRIMARY KEY,
    last_query_text TEXT,
    last_query_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    total_results_count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Session Results Table (stores search results per session)
CREATE TABLE IF NOT EXISTS session_results (
    session_result_id SERIAL PRIMARY KEY,
    session_id VARCHAR(255) NOT NULL REFERENCES search_sessions(session_id) ON DELETE CASCADE,
    frame_pkid INTEGER NOT NULL REFERENCES camera_frame_master(pkid) ON DELETE CASCADE,
    confidence_score FLOAT,
    result_order INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(session_id, frame_pkid)
);

-- Processing Status Table
CREATE TABLE IF NOT EXISTS processing_status (
    id SERIAL PRIMARY KEY,
    process_name VARCHAR(100) NOT NULL,
    last_processed_id INTEGER,
    last_run_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(50) DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- System Configuration Table
CREATE TABLE IF NOT EXISTS system_config (
    id SERIAL PRIMARY KEY,
    config_key VARCHAR(100) UNIQUE NOT NULL,
    config_value TEXT,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Behavior Analysis Table (Future Use)
CREATE TABLE IF NOT EXISTS behavior_analysis (
    id SERIAL PRIMARY KEY,
    camera_id VARCHAR(50) NOT NULL,
    frame_id VARCHAR(255) NOT NULL,
    behavior_type VARCHAR(100),
    confidence FLOAT,
    analysis_data JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_camera_frame_master_camera_id ON camera_frame_master(camera_id);
CREATE INDEX IF NOT EXISTS idx_camera_frame_master_timestamp ON camera_frame_master(timestamp);
CREATE INDEX IF NOT EXISTS idx_camera_frame_master_caption ON camera_frame_master(caption);
CREATE INDEX IF NOT EXISTS idx_faces_face_id ON faces(face_id);
CREATE INDEX IF NOT EXISTS idx_weapons_weapon ON weapons(weapon);
CREATE INDEX IF NOT EXISTS idx_lpr_plate_number ON lpr(plate_number);
CREATE INDEX IF NOT EXISTS idx_search_sessions_session_id ON search_sessions(session_id);

-- Update timestamp triggers
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Apply triggers to tables
DROP TRIGGER IF EXISTS update_camera_frame_master_updated_at ON camera_frame_master;
CREATE TRIGGER update_camera_frame_master_updated_at 
    BEFORE UPDATE ON camera_frame_master 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

DROP TRIGGER IF EXISTS update_faces_updated_at ON faces;
CREATE TRIGGER update_faces_updated_at 
    BEFORE UPDATE ON faces 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

DROP TRIGGER IF EXISTS update_weapons_updated_at ON weapons;
CREATE TRIGGER update_weapons_updated_at 
    BEFORE UPDATE ON weapons 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

DROP TRIGGER IF EXISTS update_lpr_updated_at ON lpr;
CREATE TRIGGER update_lpr_updated_at 
    BEFORE UPDATE ON lpr 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Useful views
CREATE OR REPLACE VIEW frame_summary AS
SELECT 
    cfm.pkid,
    cfm.camera_id,
    cfm.frame_id,
    cfm.timestamp,
    cfm.caption,
    CASE WHEN cfm.faces_fk IS NOT NULL THEN 'faces' END as has_faces,
    CASE WHEN cfm.weapons_fk IS NOT NULL THEN 'weapons' END as has_weapons,
    CASE WHEN cfm.lpr_fk IS NOT NULL THEN 'lpr' END as has_lpr,
    cfm.created_at
FROM camera_frame_master cfm
ORDER BY cfm.created_at DESC;

CREATE OR REPLACE VIEW uncaptioned_frames AS
SELECT 
    cfm.pkid,
    cfm.camera_id,
    cfm.frame_id,
    cfm.timestamp,
    COALESCE(f.frame_path, w.frame_path, l.frame_path) as frame_path,
    cfm.created_at
FROM camera_frame_master cfm
LEFT JOIN faces f ON cfm.faces_fk = f.pkid
LEFT JOIN weapons w ON cfm.weapons_fk = w.pkid
LEFT JOIN lpr l ON cfm.lpr_fk = l.pkid
WHERE cfm.caption IS NULL
ORDER BY cfm.created_at ASC;
