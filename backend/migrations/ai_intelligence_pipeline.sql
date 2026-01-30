-- =====================================================
-- AI Intelligence Pipeline - Database Migration
-- BioNova AI Multi-Source Biomedical Intelligence Engine
-- =====================================================
-- This migration adds NEW tables for the AI Intelligence Pipeline.
-- It does NOT modify any existing tables to maintain backward compatibility.
-- =====================================================

-- Table: ai_pipeline_runs
-- Tracks individual runs of the intelligence pipeline
CREATE TABLE IF NOT EXISTS ai_pipeline_runs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    run_id VARCHAR(50) NOT NULL UNIQUE,
    user_id INT NULL,
    
    -- Query Context
    keywords JSON NULL,
    therapeutic_areas JSON NULL,
    
    -- Execution Status
    status ENUM('PENDING', 'RUNNING', 'COMPLETED', 'FAILED', 'PARTIAL') NOT NULL DEFAULT 'PENDING',
    started_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at DATETIME NULL,
    
    -- Statistics
    total_papers_fetched INT DEFAULT 0,
    unique_papers_after_dedup INT DEFAULT 0,
    clinically_relevant_count INT DEFAULT 0,
    papers_stored INT DEFAULT 0,
    source_counts JSON NULL,
    
    -- Error Tracking
    errors JSON NULL,
    
    -- Foreign Key
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
    
    -- Indexes
    INDEX ix_pipeline_run_id (run_id),
    INDEX ix_pipeline_user (user_id),
    INDEX ix_pipeline_status (status),
    INDEX ix_pipeline_started (started_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- Table: ai_processed_papers  
-- Stores papers processed by the AI Intelligence Pipeline
CREATE TABLE IF NOT EXISTS ai_processed_papers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    pipeline_run_id INT NULL,
    
    -- Universal Identifiers
    doi VARCHAR(255) NULL,
    pmid VARCHAR(20) NULL,
    pmc_id VARCHAR(20) NULL,
    semantic_scholar_id VARCHAR(100) NULL,
    
    -- Source Tracking
    source VARCHAR(50) NOT NULL,
    source_url VARCHAR(500) NULL,
    
    -- Basic Metadata
    title TEXT NOT NULL,
    abstract LONGTEXT NULL,
    authors JSON NULL,
    journal VARCHAR(500) NULL,
    pub_date VARCHAR(50) NULL,
    publication_year INT NULL,
    
    -- Citation & Impact
    citation_count INT DEFAULT 0,
    
    -- Clinical Trial Specific
    trial_phase VARCHAR(50) NULL,
    trial_status VARCHAR(100) NULL,
    nct_id VARCHAR(20) NULL,
    
    -- AI Analysis Fields
    study_type ENUM(
        'CLINICAL_TRIAL', 'RCT', 'META_ANALYSIS', 'SYSTEMATIC_REVIEW',
        'OBSERVATIONAL', 'CASE_STUDY', 'PRECLINICAL', 'COMMENTARY', 'REVIEW', 'OTHER'
    ) DEFAULT 'OTHER',
    clinical_summary LONGTEXT NULL,
    key_outcome TEXT NULL,
    ai_confidence_score FLOAT DEFAULT 0.0,
    
    -- Clinical Impact Score (0-100)
    clinical_impact_score FLOAT DEFAULT 0.0,
    
    -- Score Components (for transparency)
    study_type_weight FLOAT DEFAULT 0.0,
    recency_score FLOAT DEFAULT 0.0,
    citation_score FLOAT DEFAULT 0.0,
    trial_phase_score FLOAT DEFAULT 0.0,
    journal_prestige_score FLOAT DEFAULT 0.0,
    relevance_to_interest FLOAT DEFAULT 0.0,
    
    -- Clinically Relevant Flag
    is_clinically_relevant BOOLEAN DEFAULT FALSE,
    
    -- Deduplication Hash
    dedup_hash VARCHAR(64) NULL,
    
    -- Timestamps
    fetched_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    analyzed_at DATETIME NULL,
    
    -- Foreign Key
    FOREIGN KEY (pipeline_run_id) REFERENCES ai_pipeline_runs(id) ON DELETE SET NULL,
    
    -- Indexes
    INDEX ix_ai_papers_doi (doi),
    INDEX ix_ai_papers_pmid (pmid),
    INDEX ix_ai_papers_dedup (dedup_hash),
    INDEX ix_ai_papers_source_date (source, pub_date),
    INDEX ix_ai_papers_impact (clinical_impact_score, is_clinically_relevant),
    INDEX ix_ai_papers_pipeline (pipeline_run_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- =====================================================
-- Notes:
-- 1. These tables are ADDITIONS only - no existing tables are modified
-- 2. SQLAlchemy will auto-create these tables on application startup
-- 3. This file is for reference/manual migration if needed
-- =====================================================
