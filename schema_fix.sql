-- Fix database schema to match models.py expectations

-- Add missing columns to faces table
ALTER TABLE faces ADD COLUMN IF NOT EXISTS frame_id VARCHAR(255);
ALTER TABLE faces ADD COLUMN IF NOT EXISTS conf_interval FLOAT;

-- Add missing columns to weapons table  
ALTER TABLE weapons ADD COLUMN IF NOT EXISTS frame_id VARCHAR(255);
ALTER TABLE weapons ADD COLUMN IF NOT EXISTS conf_interval FLOAT;

-- Add missing columns to lpr table
ALTER TABLE lpr ADD COLUMN IF NOT EXISTS frame_id VARCHAR(255);
ALTER TABLE lpr ADD COLUMN IF NOT EXISTS conf_interval FLOAT;

-- Update the column names to match (rename confidence to conf_interval if exists)
DO $$ 
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'faces' AND column_name = 'confidence') THEN
        ALTER TABLE faces DROP COLUMN confidence;
    END IF;
    
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'weapons' AND column_name = 'confidence') THEN
        ALTER TABLE weapons DROP COLUMN confidence;
    END IF;
    
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'lpr' AND column_name = 'confidence') THEN
        ALTER TABLE lpr DROP COLUMN confidence;
    END IF;
END $$;
