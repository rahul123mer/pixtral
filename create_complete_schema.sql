-- =====================================================
-- COMPLETE SURVEILLANCE DATABASE SCHEMA CREATION
-- =====================================================
-- This script creates the entire surveillance database schema
-- including all tables, indexes, foreign keys, and constraints
-- 
-- Usage: psql -U username -d database_name -f create_complete_schema.sql
-- =====================================================

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- =====================================================
-- 1. MAIN TABLES CREATION
-- =====================================================

-- Camera Frame Master Table (Main surveillance records)
CREATE TABLE IF NOT EXISTS camera_frame_master (
    pkid SERIAL PRIMARY KEY,
    camera_id VARCHAR(50) NOT NULL,
    frame_id VARCHAR(255) NOT NULL UNIQUE,
    timestamp TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    faces_fk INTEGER NULL,
    weapons_fk INTEGER NULL,
    lpr_fk INTEGER NULL,
    objects_fk INTEGER NULL,
    caption TEXT NULL,
    caption_embedding TEXT NULL,  -- JSON array of embedding vectors
    pixtral_analysis JSONB NULL,  -- Full Pixtral analysis data
    behavior TEXT NULL,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Faces Table (Face Recognition data)
CREATE TABLE IF NOT EXISTS faces (
    pkid SERIAL PRIMARY KEY,
    face_id VARCHAR(255) NULL,
    clip_id VARCHAR(255) NULL,
    frame_path TEXT NULL,  -- Can store local path or Azure URL
    clip_path TEXT NULL,   -- Can store local path or Azure URL
    track_id VARCHAR(255) NULL,
    frame_id VARCHAR(255) NULL,
    conf_interval DOUBLE PRECISION NULL,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- LPR Table (License Plate Recognition data)
CREATE TABLE IF NOT EXISTS lpr (
    pkid SERIAL PRIMARY KEY,
    plate_number VARCHAR(255) NULL,
    clip_id VARCHAR(255) NULL,
    frame_path TEXT NULL,  -- Can store local path or Azure URL
    clip_path TEXT NULL,   -- Can store local path or Azure URL
    full_text TEXT NULL,
    status VARCHAR(50) NULL,  -- 'matched', 'unmatched', 'ocr_failed'
    stopwords TEXT NULL,
    frame_id VARCHAR(255) NULL,
    conf_interval DOUBLE PRECISION NULL,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Weapons Table (Weapon Detection data)
CREATE TABLE IF NOT EXISTS weapons (
    pkid SERIAL PRIMARY KEY,
    weapon VARCHAR(255) NULL,
    clip_id VARCHAR(255) NULL,
    frame_path TEXT NULL,  -- Can store local path or Azure URL
    clip_path TEXT NULL,   -- Can store local path or Azure URL
    frame_id VARCHAR(255) NULL,
    conf_interval DOUBLE PRECISION NULL,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Objects Table (Object Detection data)
CREATE TABLE IF NOT EXISTS objects (
    pkid SERIAL PRIMARY KEY,
    object_type VARCHAR(255) NULL,
    clip_id VARCHAR(255) NULL,
    frame_path TEXT NULL,  -- Can store local path or Azure URL
    clip_path TEXT NULL,   -- Can store local path or Azure URL
    confidence DOUBLE PRECISION NULL,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Processing Status Table (System state management)
CREATE TABLE IF NOT EXISTS processing_status (
    id SERIAL PRIMARY KEY,
    process_name VARCHAR(100) NOT NULL,
    last_processed_id INTEGER NULL,
    last_run_timestamp TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(50) DEFAULT 'active',
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Search Sessions Table (User search sessions)
CREATE TABLE IF NOT EXISTS search_sessions (
    session_id VARCHAR(255) PRIMARY KEY,
    last_query_text TEXT NULL,
    last_query_timestamp TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    total_results_count INTEGER DEFAULT 0,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Session Results Table (Session search results for progressive filtering)
CREATE TABLE IF NOT EXISTS session_results (
    session_result_id SERIAL PRIMARY KEY,
    session_id VARCHAR(255) NOT NULL,
    frame_pkid INTEGER NOT NULL,
    frame_id VARCHAR(255) NULL,
    confidence_score DOUBLE PRECISION NULL,
    relevance_score DOUBLE PRECISION NULL,
    result_order INTEGER NULL,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- =====================================================
-- 2. FOREIGN KEY CONSTRAINTS
-- =====================================================

-- Link master table to child tables
ALTER TABLE camera_frame_master 
ADD CONSTRAINT IF NOT EXISTS fk_camera_frame_master_faces 
FOREIGN KEY (faces_fk) REFERENCES faces(pkid) ON DELETE SET NULL;

ALTER TABLE camera_frame_master 
ADD CONSTRAINT IF NOT EXISTS fk_camera_frame_master_weapons 
FOREIGN KEY (weapons_fk) REFERENCES weapons(pkid) ON DELETE SET NULL;

ALTER TABLE camera_frame_master 
ADD CONSTRAINT IF NOT EXISTS fk_camera_frame_master_lpr 
FOREIGN KEY (lpr_fk) REFERENCES lpr(pkid) ON DELETE SET NULL;

ALTER TABLE camera_frame_master 
ADD CONSTRAINT IF NOT EXISTS fk_camera_frame_master_objects 
FOREIGN KEY (objects_fk) REFERENCES objects(pkid) ON DELETE SET NULL;

-- Link session results to sessions and frames
ALTER TABLE session_results 
ADD CONSTRAINT IF NOT EXISTS fk_session_results_session 
FOREIGN KEY (session_id) REFERENCES search_sessions(session_id) ON DELETE CASCADE;

ALTER TABLE session_results 
ADD CONSTRAINT IF NOT EXISTS fk_session_results_frame 
FOREIGN KEY (frame_pkid) REFERENCES camera_frame_master(pkid) ON DELETE CASCADE;

-- =====================================================
-- 3. PERFORMANCE INDEXES
-- =====================================================

-- Primary lookup indexes
CREATE INDEX IF NOT EXISTS idx_camera_frame_master_frame_id ON camera_frame_master(frame_id);
CREATE INDEX IF NOT EXISTS idx_camera_frame_master_camera_id ON camera_frame_master(camera_id);
CREATE INDEX IF NOT EXISTS idx_camera_frame_master_timestamp ON camera_frame_master(timestamp);

-- Child table frame_id indexes for fast joins
CREATE INDEX IF NOT EXISTS idx_faces_frame_id ON faces(frame_id);
CREATE INDEX IF NOT EXISTS idx_lpr_frame_id ON lpr(frame_id);
CREATE INDEX IF NOT EXISTS idx_weapons_frame_id ON weapons(frame_id);

-- Search and filtering indexes
CREATE INDEX IF NOT EXISTS idx_camera_frame_master_caption ON camera_frame_master(caption) WHERE caption IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_camera_frame_master_embedding ON camera_frame_master(caption_embedding) WHERE caption_embedding IS NOT NULL;

-- Session management indexes
CREATE INDEX IF NOT EXISTS idx_search_sessions_session_id ON search_sessions(session_id);
CREATE INDEX IF NOT EXISTS idx_session_results_session_id ON session_results(session_id);
CREATE INDEX IF NOT EXISTS idx_session_results_frame_id ON session_results(frame_id);
CREATE INDEX IF NOT EXISTS idx_session_results_is_active ON session_results(is_active);
CREATE INDEX IF NOT EXISTS idx_session_results_relevance_score ON session_results(relevance_score);

-- Performance indexes for common queries
CREATE INDEX IF NOT EXISTS idx_faces_face_id ON faces(face_id) WHERE face_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_lpr_plate_number ON lpr(plate_number) WHERE plate_number IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_lpr_status ON lpr(status) WHERE status IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_weapons_weapon ON weapons(weapon) WHERE weapon IS NOT NULL;

-- Timestamp indexes for chronological queries
CREATE INDEX IF NOT EXISTS idx_faces_created_at ON faces(created_at);
CREATE INDEX IF NOT EXISTS idx_lpr_created_at ON lpr(created_at);
CREATE INDEX IF NOT EXISTS idx_weapons_created_at ON weapons(created_at);

-- =====================================================
-- 4. USEFUL VIEWS
-- =====================================================

-- Complete surveillance record view (joins master with all child data)
CREATE OR REPLACE VIEW surveillance_complete AS
SELECT 
    cfm.pkid,
    cfm.camera_id,
    cfm.frame_id,
    cfm.timestamp,
    cfm.caption,
    cfm.pixtral_analysis,
    cfm.behavior,
    
    -- Face data
    f.face_id,
    f.track_id as face_track_id,
    f.frame_path as face_frame_path,
    f.clip_path as face_clip_path,
    f.conf_interval as face_confidence,
    
    -- LPR data
    l.plate_number,
    l.status as lpr_status,
    l.full_text as plate_full_text,
    l.frame_path as lpr_frame_path,
    l.clip_path as lpr_clip_path,
    l.conf_interval as lpr_confidence,
    
    -- Weapon data
    w.weapon,
    w.frame_path as weapon_frame_path,
    w.clip_path as weapon_clip_path,
    w.conf_interval as weapon_confidence,
    
    cfm.created_at,
    cfm.updated_at
FROM camera_frame_master cfm
LEFT JOIN faces f ON cfm.faces_fk = f.pkid
LEFT JOIN lpr l ON cfm.lpr_fk = l.pkid
LEFT JOIN weapons w ON cfm.weapons_fk = w.pkid;

-- Session summary view
CREATE OR REPLACE VIEW session_summary AS
SELECT 
    ss.session_id,
    ss.last_query_text,
    ss.total_results_count,
    ss.created_at as session_created,
    COUNT(sr.session_result_id) as stored_results,
    COUNT(CASE WHEN sr.is_active THEN 1 END) as active_results,
    MAX(sr.relevance_score) as max_relevance,
    AVG(sr.relevance_score) as avg_relevance
FROM search_sessions ss
LEFT JOIN session_results sr ON ss.session_id = sr.session_id
GROUP BY ss.session_id, ss.last_query_text, ss.total_results_count, ss.created_at;

-- =====================================================
-- 5. TRIGGERS FOR AUTOMATIC TIMESTAMPS
-- =====================================================

-- Function to update timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language plpgsql;

-- Apply trigger to all tables with updated_at
CREATE TRIGGER update_camera_frame_master_updated_at 
    BEFORE UPDATE ON camera_frame_master 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_faces_updated_at 
    BEFORE UPDATE ON faces 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_lpr_updated_at 
    BEFORE UPDATE ON lpr 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_weapons_updated_at 
    BEFORE UPDATE ON weapons 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_objects_updated_at 
    BEFORE UPDATE ON objects 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_processing_status_updated_at 
    BEFORE UPDATE ON processing_status 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_search_sessions_updated_at 
    BEFORE UPDATE ON search_sessions 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- =====================================================
-- 6. INITIAL DATA SETUP
-- =====================================================

-- Insert initial processing status records
INSERT INTO processing_status (process_name, status) 
VALUES 
    ('json_ingestion', 'active'),
    ('pixtral_processing', 'active'),
    ('embedding_generation', 'active')
ON CONFLICT (process_name) DO NOTHING;

-- =====================================================
-- 7. PERMISSIONS (Optional - adjust as needed)
-- =====================================================

-- Grant permissions to application user (replace 'app_user' with your username)
-- GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO app_user;
-- GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO app_user;

-- =====================================================
-- SCHEMA CREATION COMPLETE
-- =====================================================

-- Verify schema creation
DO $$
DECLARE
    table_count INTEGER;
    index_count INTEGER;
    fk_count INTEGER;
BEGIN
    -- Count tables
    SELECT COUNT(*) INTO table_count 
    FROM information_schema.tables 
    WHERE table_schema = 'public' 
    AND table_name IN ('camera_frame_master', 'faces', 'lpr', 'weapons', 'objects', 'processing_status', 'search_sessions', 'session_results');
    
    -- Count indexes
    SELECT COUNT(*) INTO index_count 
    FROM pg_indexes 
    WHERE schemaname = 'public';
    
    -- Count foreign keys
    SELECT COUNT(*) INTO fk_count 
    FROM information_schema.table_constraints 
    WHERE constraint_type = 'FOREIGN KEY' 
    AND table_schema = 'public';
    
    RAISE NOTICE '========================================';
    RAISE NOTICE 'SURVEILLANCE DATABASE SCHEMA CREATED!';
    RAISE NOTICE '========================================';
    RAISE NOTICE 'Tables created: %', table_count;
    RAISE NOTICE 'Indexes created: %', index_count;
    RAISE NOTICE 'Foreign keys: %', fk_count;
    RAISE NOTICE '';
    RAISE NOTICE 'Schema is ready for:';
    RAISE NOTICE '✅ JSON ingestion with Azure upload';
    RAISE NOTICE '✅ Enhanced Pixtral caption processing';
    RAISE NOTICE '✅ Semantic search with embeddings';
    RAISE NOTICE '✅ Session-based progressive filtering';
    RAISE NOTICE '✅ Agent Sam API integration';
    RAISE NOTICE '✅ Production deployment';
    RAISE NOTICE '========================================';
END $$;
