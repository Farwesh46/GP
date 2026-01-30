"""
Database models for AI Intelligence Pipeline.
These are NEW tables that do not modify existing schema.
"""
from __future__ import annotations
import enum
from datetime import datetime
from typing import Optional, List
from sqlalchemy import (
    Column, Integer, String, Text, Boolean, Float, DateTime, 
    ForeignKey, Enum, JSON, text, func, Index
)
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.mysql import LONGTEXT
from app.db import Base


class PipelineStatus(enum.Enum):
    """Status of pipeline execution."""
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    PARTIAL = "PARTIAL"


class StudyType(enum.Enum):
    """Classification of study types."""
    CLINICAL_TRIAL = "CLINICAL_TRIAL"
    RANDOMIZED_CONTROLLED_TRIAL = "RCT"
    META_ANALYSIS = "META_ANALYSIS"
    SYSTEMATIC_REVIEW = "SYSTEMATIC_REVIEW"
    OBSERVATIONAL = "OBSERVATIONAL"
    CASE_STUDY = "CASE_STUDY"
    PRECLINICAL = "PRECLINICAL"
    COMMENTARY = "COMMENTARY"
    REVIEW = "REVIEW"
    OTHER = "OTHER"


class PipelineRun(Base):
    """
    Tracks individual runs of the AI Intelligence Pipeline.
    """
    __tablename__ = "ai_pipeline_runs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String(50), unique=True, nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # Can be system-triggered
    
    # Query Context
    keywords = Column(JSON, nullable=True)  # List of therapeutic keywords used
    therapeutic_areas = Column(JSON, nullable=True)  # Areas of interest
    
    # Execution Metadata
    status = Column(Enum(PipelineStatus), default=PipelineStatus.PENDING, nullable=False)
    started_at = Column(DateTime, server_default=func.now(), nullable=False)
    completed_at = Column(DateTime, nullable=True)
    
    # Statistics
    total_papers_fetched = Column(Integer, default=0)
    unique_papers_after_dedup = Column(Integer, default=0)
    clinically_relevant_count = Column(Integer, default=0)
    papers_stored = Column(Integer, default=0)
    
    # Source Breakdown
    source_counts = Column(JSON, nullable=True)  # {"pubmed": 10, "europe_pmc": 5, ...}
    
    # Error Tracking
    errors = Column(JSON, nullable=True)  # List of error messages if any
    
    # Relationships
    processed_papers = relationship("AIProcessedPaper", back_populates="pipeline_run")

    def __repr__(self) -> str:
        return f"<PipelineRun(id={self.run_id}, status={self.status})>"


class AIProcessedPaper(Base):
    """
    Stores papers processed by the AI Intelligence Pipeline.
    Contains multi-source data and AI-generated analysis.
    """
    __tablename__ = "ai_processed_papers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Pipeline Association
    pipeline_run_id = Column(Integer, ForeignKey("ai_pipeline_runs.id"), nullable=True)
    
    # Universal Identifiers
    doi = Column(String(255), nullable=True, index=True)
    pmid = Column(String(20), nullable=True, index=True)
    pmc_id = Column(String(20), nullable=True)  # Europe PMC ID
    semantic_scholar_id = Column(String(100), nullable=True)
    
    # Source Tracking
    source = Column(String(50), nullable=False)  # "pubmed", "europe_pmc", "clinical_trials", etc.
    source_url = Column(String(500), nullable=True)
    
    # Basic Metadata
    title = Column(Text, nullable=False)
    abstract = Column(LONGTEXT, nullable=True)
    authors = Column(JSON, nullable=True)  # List of author names
    journal = Column(String(500), nullable=True)
    pub_date = Column(String(50), nullable=True)
    publication_year = Column(Integer, nullable=True)
    
    # Citation & Impact
    citation_count = Column(Integer, default=0)
    
    # Clinical Trial Specific
    trial_phase = Column(String(50), nullable=True)  # "Phase 1", "Phase 2", etc.
    trial_status = Column(String(100), nullable=True)  # "Recruiting", "Completed", etc.
    nct_id = Column(String(20), nullable=True)  # ClinicalTrials.gov ID
    
    # AI Analysis Fields
    study_type = Column(Enum(StudyType), default=StudyType.OTHER)
    clinical_summary = Column(LONGTEXT, nullable=True)  # 4-sentence summary
    key_outcome = Column(Text, nullable=True)
    ai_confidence_score = Column(Float, default=0.0)  # 0.0 to 1.0
    
    # Clinical Impact Score (0-100)
    clinical_impact_score = Column(Float, default=0.0)
    
    # Score Components (for transparency)
    study_type_weight = Column(Float, default=0.0)
    recency_score = Column(Float, default=0.0)
    citation_score = Column(Float, default=0.0)
    trial_phase_score = Column(Float, default=0.0)
    journal_prestige_score = Column(Float, default=0.0)
    relevance_to_interest = Column(Float, default=0.0)
    
    # Clinically Relevant Flag
    is_clinically_relevant = Column(Boolean, default=False)
    
    # Deduplication Hash
    dedup_hash = Column(String(64), nullable=True, index=True)  # SHA256 of normalized title
    
    # Timestamps
    fetched_at = Column(DateTime, server_default=func.now(), nullable=False)
    analyzed_at = Column(DateTime, nullable=True)
    
    # Relationship
    pipeline_run = relationship("PipelineRun", back_populates="processed_papers")

    # Composite Index for efficient queries
    __table_args__ = (
        Index('ix_ai_papers_source_date', 'source', 'pub_date'),
        Index('ix_ai_papers_impact', 'clinical_impact_score', 'is_clinically_relevant'),
    )

    def __repr__(self) -> str:
        return f"<AIProcessedPaper(doi={self.doi}, title={self.title[:40]}...)>"

    @property
    def pubmed_url(self) -> str:
        """Generate PubMed link if PMID exists."""
        if self.pmid:
            return f"https://pubmed.ncbi.nlm.nih.gov/{self.pmid}/"
        return self.source_url or ""
