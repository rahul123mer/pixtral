-- Complete schema fix to match models.py expectations exactly

-- Fix LPR table - rename stop_words to stopwords and add frame_id, conf_interval
ALTER TABLE lpr DROP COLUMN IF EXISTS stop_words;
ALTER TABLE lpr ADD COLUMN IF NOT EXISTS stopwords TEXT;
ALTER TABLE lpr ADD COLUMN IF NOT EXISTS frame_id VARCHAR(255);
ALTER TABLE lpr ADD COLUMN IF NOT EXISTS conf_interval FLOAT;

-- Remove confidence column if it exists (models use conf_interval)
ALTER TABLE lpr DROP COLUMN IF EXISTS confidence;

-- Ensure all child tables have the required columns
-- Faces table should be good already, but verify
-- Weapons table should be good already, but verify

-- Check and fix weapons table
ALTER TABLE weapons ADD COLUMN IF NOT EXISTS frame_id VARCHAR(255); 
ALTER TABLE weapons ADD COLUMN IF NOT EXISTS conf_interval FLOAT;
ALTER TABLE weapons DROP COLUMN IF EXISTS confidence;

-- Check and fix faces table  
ALTER TABLE faces ADD COLUMN IF NOT EXISTS frame_id VARCHAR(255);
ALTER TABLE faces ADD COLUMN IF NOT EXISTS conf_interval FLOAT;
ALTER TABLE faces DROP COLUMN IF EXISTS confidence;
