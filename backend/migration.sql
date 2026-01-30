-- Database Migration SQL for BioNova AI
-- Run this in your MySQL client to add missing columns to papers table

USE pubmed_monitor;

-- Add missing columns to papers table
-- Note: If a column already exists, you'll get an error but it's safe to ignore

ALTER TABLE papers ADD COLUMN relevance_rating VARCHAR(50);
ALTER TABLE papers ADD COLUMN confidence_score FLOAT;
ALTER TABLE papers ADD COLUMN matching_rate FLOAT;
ALTER TABLE papers ADD COLUMN why_it_matters TEXT;
ALTER TABLE papers ADD COLUMN clinical_significance TEXT;
ALTER TABLE papers ADD COLUMN research_impact TEXT;
ALTER TABLE papers ADD COLUMN confidence FLOAT;

-- Verify the changes
DESCRIBE papers;

-- Optional: Set default values for existing rows
UPDATE papers 
SET 
    confidence_score = 75.0,
    confidence = 75.0,
    matching_rate = 70.0
WHERE confidence_score IS NULL;
