-- PostgreSQL Schema for Pixtral Surveillance System
-- Based on the Excel design with proper relationships and indexes

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Enable vector extension for embeddings
CREATE EXTENSION IF NOT EXISTS vector;

-- Camera Frame Master table - Central table linking all detections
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
    caption_embedding VECTOR(4096),    -- Embeddings for caption (assuming 4096 dimensions)
    pixtral_analysis JSONB,             -- Complete Pixtral JSON analysis
    behavior TEXT,                      -- Optional future use
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for camera_frame_master
CREATE INDEX IF NOT EXISTS idx_camera_frame_master_camera_id ON camera_frame_master(camera_id);
CREATE INDEX IF NOT EXISTS idx_camera_frame_master_timestamp ON camera_frame_master(timestamp);
CREATE INDEX IF NOT EXISTS idx_camera_frame_master_frame_id ON camera_frame_master(frame_id);
CREATE INDEX IF NOT EXISTS idx_camera_frame_master_caption_null ON camera_frame_master(pkid) WHERE caption IS NULL;

-- Face Recognition detections table
CREATE TABLE IF NOT EXISTS faces (
    pkid SERIAL PRIMARY KEY,
    face_id VARCHAR(255) NOT NULL,
    frame_id VARCHAR(255) NOT NULL REFERENCES camera_frame_master(frame_id) ON DELETE CASCADE,
    clip_id VARCHAR(255),
    frame_path VARCHAR(500),
    clip_path VARCHAR(500),
    conf_interval REAL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for faces
CREATE INDEX IF NOT EXISTS idx_faces_frame_id ON faces(frame_id);
CREATE INDEX IF NOT EXISTS idx_faces_face_id ON faces(face_id);
CREATE INDEX IF NOT EXISTS idx_faces_confidence ON faces(conf_interval);

-- Weapon Detection results table
CREATE TABLE IF NOT EXISTS weapons (
    pkid SERIAL PRIMARY KEY,
    weapon VARCHAR(255) NOT NULL,
    frame_id VARCHAR(255) NOT NULL REFERENCES camera_frame_master(frame_id) ON DELETE CASCADE,
    clip_id VARCHAR(255),
    frame_path VARCHAR(500),
    clip_path VARCHAR(500),
    conf_interval REAL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for weapons
CREATE INDEX IF NOT EXISTS idx_weapons_frame_id ON weapons(frame_id);
CREATE INDEX IF NOT EXISTS idx_weapons_weapon ON weapons(weapon);
CREATE INDEX IF NOT EXISTS idx_weapons_confidence ON weapons(conf_interval);

-- License Plate Recognition results table
CREATE TABLE IF NOT EXISTS lpr (
    pkid SERIAL PRIMARY KEY,
    plate_number VARCHAR(50),
    stopwords VARCHAR(255),
    full_text TEXT,
    status VARCHAR(20) NOT NULL DEFAULT 'unmatched' CHECK (status IN ('matched', 'unmatched', 'ocr_failed')),
    frame_id VARCHAR(255) NOT NULL REFERENCES camera_frame_master(frame_id) ON DELETE CASCADE,
    clip_id VARCHAR(255),
    frame_path VARCHAR(500),
    clip_path VARCHAR(500),
    conf_interval REAL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for lpr
CREATE INDEX IF NOT EXISTS idx_lpr_frame_id ON lpr(frame_id);
CREATE INDEX IF NOT EXISTS idx_lpr_plate_number ON lpr(plate_number);
CREATE INDEX IF NOT EXISTS idx_lpr_status ON lpr(status);
CREATE INDEX IF NOT EXISTS idx_lpr_confidence ON lpr(conf_interval);

-- Generic Objects table (future use)
CREATE TABLE IF NOT EXISTS objects (
    pkid SERIAL PRIMARY KEY,
    object_type VARCHAR(255) NOT NULL,
    frame_id VARCHAR(255) NOT NULL REFERENCES camera_frame_master(frame_id) ON DELETE CASCADE,
    clip_id VARCHAR(255),
    frame_path VARCHAR(500),
    clip_path VARCHAR(500),
    conf_interval REAL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for objects
CREATE INDEX IF NOT EXISTS idx_objects_frame_id ON objects(frame_id);
CREATE INDEX IF NOT EXISTS idx_objects_type ON objects(object_type);

-- Add foreign key constraints for camera_frame_master to child tables
-- Note: These are added after all tables are created to avoid dependency issues

-- Drop existing constraints if they exist (for reset scenarios)
DO $$ BEGIN
    ALTER TABLE camera_frame_master DROP CONSTRAINT IF EXISTS fk_camera_frame_master_faces;
    ALTER TABLE camera_frame_master DROP CONSTRAINT IF EXISTS fk_camera_frame_master_weapons;
    ALTER TABLE camera_frame_master DROP CONSTRAINT IF EXISTS fk_camera_frame_master_lpr;
    ALTER TABLE camera_frame_master DROP CONSTRAINT IF EXISTS fk_camera_frame_master_objects;
EXCEPTION
    WHEN undefined_object THEN NULL;
END $$;

-- Add foreign key constraints
ALTER TABLE camera_frame_master 
ADD CONSTRAINT fk_camera_frame_master_faces 
FOREIGN KEY (faces_fk) REFERENCES faces(pkid) ON DELETE SET NULL;

ALTER TABLE camera_frame_master 
ADD CONSTRAINT fk_camera_frame_master_weapons 
FOREIGN KEY (weapons_fk) REFERENCES weapons(pkid) ON DELETE SET NULL;

ALTER TABLE camera_frame_master 
ADD CONSTRAINT fk_camera_frame_master_lpr 
FOREIGN KEY (lpr_fk) REFERENCES lpr(pkid) ON DELETE SET NULL;

ALTER TABLE camera_frame_master 
ADD CONSTRAINT fk_camera_frame_master_objects 
FOREIGN KEY (objects_fk) REFERENCES objects(pkid) ON DELETE SET NULL;

-- Behavior Analysis table (future use)
CREATE TABLE IF NOT EXISTS behavior_analysis (
    pkid SERIAL PRIMARY KEY,
    frame_id VARCHAR(255) NOT NULL REFERENCES camera_frame_master(frame_id) ON DELETE CASCADE,
    behavior_type VARCHAR(255) NOT NULL,
    description TEXT,
    confidence REAL,
    metadata JSONB,                     -- Store additional behavior data
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for behavior_analysis
CREATE INDEX IF NOT EXISTS idx_behavior_frame_id ON behavior_analysis(frame_id);
CREATE INDEX IF NOT EXISTS idx_behavior_type ON behavior_analysis(behavior_type);

-- System metadata table for tracking processing status
CREATE TABLE IF NOT EXISTS processing_status (
    pkid SERIAL PRIMARY KEY,
    camera_id VARCHAR(50) NOT NULL,
    last_processed_file VARCHAR(255),
    last_captioned_frame_id INTEGER,
    status_type VARCHAR(50) NOT NULL CHECK (status_type IN ('polling', 'captioning')),
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE(camera_id, status_type)
);

-- Indexes for processing_status
CREATE INDEX IF NOT EXISTS idx_processing_status_camera ON processing_status(camera_id);
CREATE INDEX IF NOT EXISTS idx_processing_status_type ON processing_status(status_type);

-- System configuration table
CREATE TABLE IF NOT EXISTS system_config (
    key VARCHAR(100) PRIMARY KEY,
    value TEXT,
    description TEXT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert default system configuration
INSERT INTO system_config (key, value, description) VALUES
    ('schema_version', '1.0', 'Database schema version'),
    ('pixtral_enabled', 'true', 'Enable Pixtral captioning'),
    ('last_maintenance', CURRENT_TIMESTAMP::TEXT, 'Last maintenance timestamp')
ON CONFLICT (key) DO NOTHING;

-- Create a view for frame summary with detection counts
CREATE OR REPLACE VIEW frame_summary AS
SELECT 
    cfm.pkid,
    cfm.camera_id,
    cfm.frame_id,
    cfm.timestamp,
    cfm.caption,
    COALESCE(f.face_count, 0) as face_count,
    COALESCE(w.weapon_count, 0) as weapon_count,
    COALESCE(l.lpr_count, 0) as lpr_count,
    COALESCE(o.object_count, 0) as object_count,
    cfm.created_at
FROM camera_frame_master cfm
LEFT JOIN (
    SELECT frame_id, COUNT(*) as face_count 
    FROM faces 
    GROUP BY frame_id
) f ON cfm.frame_id = f.frame_id
LEFT JOIN (
    SELECT frame_id, COUNT(*) as weapon_count 
    FROM weapons 
    GROUP BY frame_id
) w ON cfm.frame_id = w.frame_id
LEFT JOIN (
    SELECT frame_id, COUNT(*) as lpr_count 
    FROM lpr 
    GROUP BY frame_id
) l ON cfm.frame_id = l.frame_id
LEFT JOIN (
    SELECT frame_id, COUNT(*) as object_count 
    FROM objects 
    GROUP BY frame_id
) o ON cfm.frame_id = o.frame_id;

-- Create a view for uncaptioned frames by camera
CREATE OR REPLACE VIEW uncaptioned_frames AS
SELECT 
    camera_id,
    COUNT(*) as uncaptioned_count,
    MIN(pkid) as oldest_uncaptioned_pkid,
    MAX(pkid) as newest_uncaptioned_pkid,
    MIN(timestamp) as oldest_timestamp,
    MAX(timestamp) as newest_timestamp
FROM camera_frame_master 
WHERE caption IS NULL 
GROUP BY camera_id;

-- Create function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create triggers to automatically update updated_at
CREATE TRIGGER update_camera_frame_master_updated_at 
    BEFORE UPDATE ON camera_frame_master 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_processing_status_updated_at 
    BEFORE UPDATE ON processing_status 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_system_config_updated_at 
    BEFORE UPDATE ON system_config 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Grant permissions (adjust as needed for your environment)
-- GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO aibox_user;
-- GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO aibox_user;

-- Create some useful utility functions
CREATE OR REPLACE FUNCTION get_camera_stats(p_camera_id VARCHAR(50))
RETURNS TABLE(
    camera_id VARCHAR(50),
    total_frames BIGINT,
    captioned_frames BIGINT,
    uncaptioned_frames BIGINT,
    total_faces BIGINT,
    total_weapons BIGINT,
    total_lpr BIGINT,
    first_frame_time TIMESTAMP,
    last_frame_time TIMESTAMP
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        p_camera_id,
        COUNT(cfm.pkid),
        COUNT(cfm.pkid) FILTER (WHERE cfm.caption IS NOT NULL),
        COUNT(cfm.pkid) FILTER (WHERE cfm.caption IS NULL),
        COALESCE(SUM(f.cnt), 0),
        COALESCE(SUM(w.cnt), 0),
        COALESCE(SUM(l.cnt), 0),
        MIN(cfm.timestamp),
        MAX(cfm.timestamp)
    FROM camera_frame_master cfm
    LEFT JOIN (SELECT frame_id, COUNT(*) as cnt FROM faces GROUP BY frame_id) f 
        ON cfm.frame_id = f.frame_id
    LEFT JOIN (SELECT frame_id, COUNT(*) as cnt FROM weapons GROUP BY frame_id) w 
        ON cfm.frame_id = w.frame_id
    LEFT JOIN (SELECT frame_id, COUNT(*) as cnt FROM lpr GROUP BY frame_id) l 
        ON cfm.frame_id = l.frame_id
    WHERE cfm.camera_id = p_camera_id;
END;
$$ LANGUAGE plpgsql;

-- Function to clean up old data (optional)
CREATE OR REPLACE FUNCTION cleanup_old_data(days_to_keep INTEGER DEFAULT 30)
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
    cutoff_date TIMESTAMP;
BEGIN
    cutoff_date := CURRENT_TIMESTAMP - INTERVAL '1 day' * days_to_keep;
    
    -- Delete old frames and their associated detections (cascading)
    DELETE FROM camera_frame_master 
    WHERE timestamp < cutoff_date;
    
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

-- Insert a test record to verify schema
INSERT INTO camera_frame_master (camera_id, frame_id, timestamp) 
VALUES ('SCHEMA_TEST', 'test_frame_schema_verification', CURRENT_TIMESTAMP)
ON CONFLICT (frame_id) DO NOTHING;

-- Clean up test record
DELETE FROM camera_frame_master WHERE frame_id = 'test_frame_schema_verification';

-- Schema initialization complete
SELECT 'Pixtral Surveillance PostgreSQL schema initialized successfully!' as status;
