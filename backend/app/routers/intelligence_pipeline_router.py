"""
FastAPI Router for AI Intelligence Pipeline.
Provides endpoints to run and monitor the multi-source biomedical intelligence pipeline.
"""
from __future__ import annotations
from typing import List, Optional
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.auth import get_current_user, get_current_user_optional
from app.db import get_db
from app.models import User

from app.ai_intelligence_pipeline import run_intelligence_pipeline
from app.ai_intelligence_pipeline.models import PipelineRun, AIProcessedPaper, PipelineStatus

router = APIRouter(prefix="/ai", tags=["AI Intelligence Pipeline"])


# ===========================
# Request/Response Schemas
# ===========================
class PipelineRunRequest(BaseModel):
    """Request schema for running the intelligence pipeline."""
    keywords: List[str] = Field(
        ...,
        min_length=1,
        description="At least one therapeutic/research keyword is required"
    )
    therapeutic_areas: Optional[List[str]] = Field(
        default=None,
        description="Optional therapeutic areas of interest for personalization"
    )
    max_papers_per_source: int = Field(
        default=10,
        ge=1,
        le=50,
        description="Maximum papers to fetch from each source (1-50)"
    )
    days_back: int = Field(
        default=30,
        ge=1,
        le=365,
        description="Look back period in days (1-365)"
    )


class PipelineRunResponse(BaseModel):
    """Response schema for pipeline execution."""
    success: bool
    message: str
    run_id: str
    status: str
    statistics: Optional[dict] = None
    source_breakdown: Optional[dict] = None
    top_papers: Optional[List[dict]] = None
    errors: List[str] = []


class PipelineStatusResponse(BaseModel):
    """Response schema for pipeline status check."""
    run_id: str
    status: str
    started_at: datetime
    completed_at: Optional[datetime]
    statistics: dict
    errors: Optional[List[str]]


class ProcessedPaperResponse(BaseModel):
    """Response schema for processed papers."""
    id: int
    title: str
    doi: Optional[str]
    pmid: Optional[str]
    source: str
    clinical_impact_score: float
    study_type: str
    clinical_summary: Optional[str]
    key_outcome: Optional[str]
    journal: Optional[str]
    pub_date: Optional[str]
    citation_count: int
    url: Optional[str]


# ===========================
# Background Task Storage
# ===========================
# Simple in-memory storage for background task results
# In production, use Redis or database polling
_background_results = {}


async def _run_pipeline_background(
    run_id: str,
    keywords: List[str],
    therapeutic_areas: List[str],
    user_id: Optional[int],
    max_papers_per_source: int,
    days_back: int
):
    """Background task to run the intelligence pipeline."""
    try:
        result = await run_intelligence_pipeline(
            keywords=keywords,
            therapeutic_areas=therapeutic_areas,
            user_id=user_id,
            max_papers_per_source=max_papers_per_source,
            days_back=days_back
        )
        _background_results[run_id] = {
            "status": "completed",
            "result": result,
            "completed_at": datetime.now()
        }
    except Exception as e:
        _background_results[run_id] = {
            "status": "failed",
            "error": str(e),
            "completed_at": datetime.now()
        }


# ===========================
# API Endpoints
# ===========================
@router.post("/run-intelligence-pipeline", response_model=PipelineRunResponse)
async def run_pipeline_endpoint(
    request: PipelineRunRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    🧠 Run the Multi-Source Biomedical Intelligence Pipeline.
    
    This endpoint triggers a comprehensive AI-powered analysis workflow that:
    
    1. **Collects papers** from 6 sources (PubMed, Europe PMC, ClinicalTrials.gov, 
       Semantic Scholar, CrossRef, bioRxiv/medRxiv)
    2. **Deduplicates** papers by DOI and title similarity
    3. **Filters** for clinical relevance using LLM analysis
    4. **Analyzes** papers for clinical summary, study type, and key outcomes
    5. **Scores** papers using Clinical Impact Score (0-100)
    6. **Stores** results in the database for retrieval
    
    The pipeline runs as a background task to avoid blocking. Use the 
    `/ai/pipeline-status/{run_id}` endpoint to check status.
    
    **Note**: Requires authentication. Premium users get priority processing.
    """
    import uuid
    run_id = str(uuid.uuid4())
    
    # Store initial status
    _background_results[run_id] = {
        "status": "running",
        "started_at": datetime.now()
    }
    
    # Add to background tasks
    background_tasks.add_task(
        _run_pipeline_background,
        run_id=run_id,
        keywords=request.keywords,
        therapeutic_areas=request.therapeutic_areas or request.keywords,
        user_id=current_user.id,
        max_papers_per_source=request.max_papers_per_source,
        days_back=request.days_back
    )
    
    return PipelineRunResponse(
        success=True,
        message="Intelligence pipeline started. Use the run_id to check status.",
        run_id=run_id,
        status="running",
        errors=[]
    )


@router.post("/run-intelligence-pipeline-sync", response_model=PipelineRunResponse)
async def run_pipeline_sync_endpoint(
    request: PipelineRunRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    🧠 Run the Intelligence Pipeline (Synchronous).
    
    Same as `/run-intelligence-pipeline` but waits for completion.
    May take 30-120 seconds depending on paper count and LLM response times.
    
    Use this for smaller queries or when you need immediate results.
    """
    try:
        result = await run_intelligence_pipeline(
            keywords=request.keywords,
            therapeutic_areas=request.therapeutic_areas or request.keywords,
            user_id=current_user.id,
            max_papers_per_source=request.max_papers_per_source,
            days_back=request.days_back
        )
        
        return PipelineRunResponse(
            success=True,
            message="Intelligence pipeline completed successfully.",
            run_id=result.get("run_id", "unknown"),
            status=result.get("status", "completed"),
            statistics=result.get("statistics"),
            source_breakdown=result.get("source_breakdown"),
            top_papers=result.get("top_papers"),
            errors=result.get("errors", [])
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Pipeline execution failed: {str(e)}"
        )


@router.get("/pipeline-status/{run_id}", response_model=PipelineStatusResponse)
async def get_pipeline_status(
    run_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    📊 Check the status of a running intelligence pipeline.
    
    Returns the current status, statistics, and any errors encountered.
    """
    # Check in-memory results first
    if run_id in _background_results:
        bg_result = _background_results[run_id]
        
        if bg_result["status"] == "running":
            return PipelineStatusResponse(
                run_id=run_id,
                status="running",
                started_at=bg_result.get("started_at", datetime.now()),
                completed_at=None,
                statistics={"message": "Pipeline is still running..."},
                errors=None
            )
        
        if bg_result["status"] == "completed":
            result = bg_result.get("result", {})
            return PipelineStatusResponse(
                run_id=run_id,
                status="completed",
                started_at=bg_result.get("started_at", datetime.now()),
                completed_at=bg_result.get("completed_at"),
                statistics=result.get("statistics", {}),
                errors=result.get("errors")
            )
        
        if bg_result["status"] == "failed":
            return PipelineStatusResponse(
                run_id=run_id,
                status="failed",
                started_at=bg_result.get("started_at", datetime.now()),
                completed_at=bg_result.get("completed_at"),
                statistics={},
                errors=[bg_result.get("error", "Unknown error")]
            )
    
    # Check database
    result = await db.execute(
        select(PipelineRun).where(PipelineRun.run_id == run_id)
    )
    pipeline_run = result.scalar_one_or_none()
    
    if not pipeline_run:
        raise HTTPException(status_code=404, detail=f"Pipeline run {run_id} not found")
    
    return PipelineStatusResponse(
        run_id=run_id,
        status=pipeline_run.status.value if pipeline_run.status else "unknown",
        started_at=pipeline_run.started_at,
        completed_at=pipeline_run.completed_at,
        statistics={
            "total_fetched": pipeline_run.total_papers_fetched,
            "unique_papers": pipeline_run.unique_papers_after_dedup,
            "clinically_relevant": pipeline_run.clinically_relevant_count,
            "stored": pipeline_run.papers_stored,
            "source_breakdown": pipeline_run.source_counts
        },
        errors=pipeline_run.errors
    )


@router.get("/pipeline-results/{run_id}", response_model=List[ProcessedPaperResponse])
async def get_pipeline_results(
    run_id: str,
    limit: int = Query(default=20, ge=1, le=100),
    min_score: float = Query(default=0, ge=0, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    📄 Get processed papers from a completed pipeline run.
    
    Returns papers sorted by Clinical Impact Score (descending).
    Filter by minimum score to get only high-impact papers.
    """
    # Get pipeline run
    run_result = await db.execute(
        select(PipelineRun).where(PipelineRun.run_id == run_id)
    )
    pipeline_run = run_result.scalar_one_or_none()
    
    if not pipeline_run:
        raise HTTPException(status_code=404, detail=f"Pipeline run {run_id} not found")
    
    # Get papers
    papers_result = await db.execute(
        select(AIProcessedPaper)
        .where(AIProcessedPaper.pipeline_run_id == pipeline_run.id)
        .where(AIProcessedPaper.clinical_impact_score >= min_score)
        .order_by(desc(AIProcessedPaper.clinical_impact_score))
        .limit(limit)
    )
    papers = papers_result.scalars().all()
    
    return [
        ProcessedPaperResponse(
            id=p.id,
            title=p.title,
            doi=p.doi,
            pmid=p.pmid,
            source=p.source,
            clinical_impact_score=p.clinical_impact_score or 0,
            study_type=p.study_type.value if p.study_type else "OTHER",
            clinical_summary=p.clinical_summary,
            key_outcome=p.key_outcome,
            journal=p.journal,
            pub_date=p.pub_date,
            citation_count=p.citation_count or 0,
            url=p.source_url or p.pubmed_url
        )
        for p in papers
    ]


@router.get("/recent-pipelines", response_model=List[PipelineStatusResponse])
async def get_recent_pipelines(
    limit: int = Query(default=10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    📜 Get recent pipeline runs for the current user.
    """
    result = await db.execute(
        select(PipelineRun)
        .where(PipelineRun.user_id == current_user.id)
        .order_by(desc(PipelineRun.started_at))
        .limit(limit)
    )
    runs = result.scalars().all()
    
    return [
        PipelineStatusResponse(
            run_id=run.run_id,
            status=run.status.value if run.status else "unknown",
            started_at=run.started_at,
            completed_at=run.completed_at,
            statistics={
                "total_fetched": run.total_papers_fetched,
                "unique_papers": run.unique_papers_after_dedup,
                "clinically_relevant": run.clinically_relevant_count,
                "stored": run.papers_stored
            },
            errors=run.errors
        )
        for run in runs
    ]


@router.get("/top-papers")
async def get_top_papers_global(
    days: int = Query(default=7, ge=1, le=90),
    limit: int = Query(default=20, ge=1, le=100),
    source: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db)
):
    """
    🏆 Get top-scoring papers across all pipeline runs.
    
    Useful for discovering highest-impact research regardless of search keywords.
    """
    cutoff_date = datetime.now() - timedelta(days=days)
    
    query = (
        select(AIProcessedPaper)
        .where(AIProcessedPaper.fetched_at >= cutoff_date)
        .where(AIProcessedPaper.is_clinically_relevant == True)
        .order_by(desc(AIProcessedPaper.clinical_impact_score))
        .limit(limit)
    )
    
    if source:
        query = query.where(AIProcessedPaper.source == source)
    
    result = await db.execute(query)
    papers = result.scalars().all()
    
    return {
        "period_days": days,
        "total_count": len(papers),
        "papers": [
            {
                "id": p.id,
                "title": p.title,
                "doi": p.doi,
                "pmid": p.pmid,
                "source": p.source,
                "clinical_impact_score": p.clinical_impact_score,
                "study_type": p.study_type.value if p.study_type else "OTHER",
                "clinical_summary": p.clinical_summary,
                "journal": p.journal,
                "pub_date": p.pub_date,
                "url": p.source_url or p.pubmed_url
            }
            for p in papers
        ]
    }


@router.get("/sources")
async def get_available_sources():
    """
    📚 Get list of available data sources in the intelligence pipeline.
    """
    return {
        "sources": [
            {
                "id": "pubmed",
                "name": "PubMed",
                "description": "NCBI's primary biomedical literature database",
                "url": "https://pubmed.ncbi.nlm.nih.gov/"
            },
            {
                "id": "europe_pmc",
                "name": "Europe PMC",
                "description": "European life sciences literature with open access focus",
                "url": "https://europepmc.org/"
            },
            {
                "id": "clinical_trials",
                "name": "ClinicalTrials.gov",
                "description": "Registry of clinical studies worldwide",
                "url": "https://clinicaltrials.gov/"
            },
            {
                "id": "semantic_scholar",
                "name": "Semantic Scholar",
                "description": "AI-powered academic search with citation analysis",
                "url": "https://www.semanticscholar.org/"
            },
            {
                "id": "crossref",
                "name": "CrossRef",
                "description": "DOI metadata and citation registry",
                "url": "https://www.crossref.org/"
            },
            {
                "id": "biorxiv",
                "name": "bioRxiv",
                "description": "Preprint server for biology",
                "url": "https://www.biorxiv.org/"
            },
            {
                "id": "medrxiv",
                "name": "medRxiv",
                "description": "Preprint server for health sciences",
                "url": "https://www.medrxiv.org/"
            }
        ]
    }
