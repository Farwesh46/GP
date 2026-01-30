"""
LangGraph Workflow for Multi-Source Biomedical Intelligence Pipeline.
Orchestrates the complete AI processing workflow.
"""
from __future__ import annotations
import asyncio
import hashlib
import json
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, TypedDict
from difflib import SequenceMatcher

from langgraph.graph import StateGraph, END
from langchain_community.llms import Ollama
from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.config import get_settings
from app.db import AsyncSessionLocal

from .tools.base import PaperResult
from .tools.pubmed_tool import PubMedTool
from .tools.europe_pmc_tool import EuropePMCTool
from .tools.clinical_trials_tool import ClinicalTrialsTool
from .tools.semantic_scholar_tool import SemanticScholarTool
from .tools.crossref_tool import CrossRefTool
from .tools.biorxiv_tool import BioRxivTool
from .tools.springer_tool import SpringerNatureTool
from .prompts import CLINICAL_FILTER_PROMPT, PAPER_ANALYSIS_PROMPT
from .scoring import calculate_clinical_impact
from .models import AIProcessedPaper, PipelineRun, PipelineStatus, StudyType

settings = get_settings()


# ===========================
# State Schema
# ===========================
class PipelineState(TypedDict):
    """State passed between nodes in the LangGraph workflow."""
    
    # Input parameters
    run_id: str
    keywords: List[str]
    therapeutic_areas: List[str]
    user_id: Optional[int]
    max_papers_per_source: int
    days_back: int
    
    # Collected papers (raw from sources)
    collected_papers: List[Dict[str, Any]]
    source_counts: Dict[str, int]
    
    # Processed papers
    deduplicated_papers: List[Dict[str, Any]]
    clinically_relevant_papers: List[Dict[str, Any]]
    analyzed_papers: List[Dict[str, Any]]
    scored_papers: List[Dict[str, Any]]
    
    # Final results
    stored_paper_ids: List[int]
    
    # Metadata
    errors: List[str]
    status: str


# ===========================
# Pydantic Models for LLM Outputs
# ===========================
class ClinicalFilterOutput(BaseModel):
    """Output schema for clinical relevance filtering."""
    is_clinically_relevant: bool = Field(description="Whether the paper is clinically relevant")
    confidence: float = Field(description="Confidence score 0.0-1.0")
    reasoning: str = Field(description="Brief explanation")


class PaperAnalysisOutput(BaseModel):
    """Output schema for paper analysis."""
    clinical_summary: str = Field(description="4-sentence clinical summary")
    study_type: str = Field(description="Study type classification")
    key_outcome: str = Field(description="Primary finding")
    confidence_score: float = Field(description="Confidence 0.0-1.0")


# ===========================
# LLM Client
# ===========================
def get_llm():
    """Get Ollama LLM instance configured for BioNova AI."""
    return Ollama(
        base_url=settings.OLLAMA_BASE_URL,
        model=settings.OLLAMA_MODEL,
        temperature=0.1,
        format="json"
    )


# ===========================
# Node Implementations
# ===========================
async def collect_papers_node(state: PipelineState) -> Dict[str, Any]:
    """
    Node 1: Collect papers from all biomedical sources.
    Calls each tool in parallel for efficiency.
    """
    print("LangGraph Node Executed: collect_papers_node")
    keywords = state["keywords"]
    max_per_source = state.get("max_papers_per_source", 10)
    days_back = state.get("days_back", 30)
    
    # Initialize tools
    # Reordered to ensure non-PubMed sources are prioritized during deduplication
    tools = {
        "springer_nature": SpringerNatureTool(),
        "europe_pmc": EuropePMCTool(),
        "clinical_trials": ClinicalTrialsTool(),
        "semantic_scholar": SemanticScholarTool(),
        "crossref": CrossRefTool(),
        "biorxiv": BioRxivTool(),
        "pubmed": PubMedTool()
    }
    
    # Run all tools concurrently
    async def run_tool(name: str, tool):
        print(f"Calling tool: {name}")
        try:
            result = await tool._arun(
                keywords=keywords,
                max_results=max_per_source,
                days_back=days_back
            )
            return name, result
        except Exception as e:
            return name, {"success": False, "source": name, "error": str(e), "papers": []}
    
    tasks = [run_tool(name, tool) for name, tool in tools.items()]
    results = await asyncio.gather(*tasks)
    
    # Aggregate results
    all_papers = []
    source_counts = {}
    errors = list(state.get("errors", []))
    
    for source_name, result in results:
        if result.get("success"):
            papers = result.get("papers", [])
            source_counts[source_name] = len(papers)
            all_papers.extend(papers)
        else:
            error_msg = f"{source_name}: {result.get('error', 'Unknown error')}"
            errors.append(error_msg)
            source_counts[source_name] = 0
    
    return {
        "collected_papers": all_papers,
        "source_counts": source_counts,
        "errors": errors,
        "status": "collected"
    }


async def debug_node(state: PipelineState) -> Dict[str, Any]:
    """
    Debug Node: Print number of papers fetched from each source.
    """
    print("LangGraph Node Executed: debug_node")
    counts = state.get("source_counts", {})
    print("\n" + "="*40)
    print("🔎 PIPELINE DATA COLLECTION DEBUG")
    print("="*40)
    
    sources = ["pubmed", "europe_pmc", "clinical_trials", "semantic_scholar", "crossref", "biorxiv"]
    
    has_zeros = False
    for source in sources:
        count = counts.get(source, 0)
        status = "✅" if count > 0 else "❌"
        print(f"{status} {source}: {count} papers")
        
        if count == 0:
            has_zeros = True
            
    if has_zeros:
        print("\n⚠️ WARNING: Some sources returned 0 papers.")
    print("="*40 + "\n")
    
    return {"status": "debugged"}


async def deduplicate_node(state: PipelineState) -> Dict[str, Any]:
    """
    Node 2: Remove duplicates based on DOI and title similarity.
    Uses both exact DOI matching and fuzzy title matching.
    """
    print("LangGraph Node Executed: deduplicate_node")
    papers = state["collected_papers"]
    
    if not papers:
        return {"deduplicated_papers": [], "status": "deduplicated"}
    
    seen_dois = set()
    seen_titles = {}  # title_hash -> paper
    unique_papers = []
    
    def normalize_title(title: str) -> str:
        """Normalize title for comparison."""
        if not title:
            return ""
        return "".join(c.lower() for c in title if c.isalnum())
    
    def titles_are_similar(title1: str, title2: str, threshold: float = 0.85) -> bool:
        """Check if two titles are similar using SequenceMatcher."""
        norm1 = normalize_title(title1)
        norm2 = normalize_title(title2)
        if not norm1 or not norm2:
            return False
        return SequenceMatcher(None, norm1, norm2).ratio() >= threshold
    
    for paper in papers:
        doi = paper.get("doi")
        title = paper.get("title", "")
        
        # Skip if exact DOI match
        if doi and doi in seen_dois:
            continue
        
        # Check title similarity
        is_duplicate = False
        normalized = normalize_title(title)
        
        for seen_normalized, _ in seen_titles.items():
            if titles_are_similar(title, seen_normalized):
                is_duplicate = True
                break
        
        if is_duplicate:
            continue
        
        # Mark as seen
        if doi:
            seen_dois.add(doi)
        if normalized:
            seen_titles[normalized] = paper
        
        # Add deduplication hash
        paper["dedup_hash"] = hashlib.sha256(normalized.encode()).hexdigest()[:64]
        unique_papers.append(paper)
    
    return {
        "deduplicated_papers": unique_papers,
        "status": "deduplicated"
    }


async def clinical_filter_node(state: PipelineState) -> Dict[str, Any]:
    """
    Node 3: LLM-powered clinical relevance filtering.
    Filters papers to only those clinically relevant.
    """
    print("LangGraph Node Executed: clinical_filter_node")
    papers = state["deduplicated_papers"]
    keywords = state["keywords"]
    errors = list(state.get("errors", []))
    
    if not papers:
        return {"clinically_relevant_papers": [], "status": "filtered"}
    
    llm = get_llm()
    clinically_relevant = []
    
    # Process in batches to avoid overwhelming LLM
    batch_size = 5
    
    for i in range(0, len(papers), batch_size):
        batch = papers[i:i + batch_size]
        
        for paper in batch:
            try:
                # Quick heuristic pre-filter
                title = paper.get("title", "").lower()
                abstract = paper.get("abstract", "") or ""
                
                # Check for clinical indicators in title/abstract
                clinical_indicators = [
                    "trial", "patient", "clinical", "treatment", "therapy",
                    "efficacy", "safety", "randomized", "phase", "outcome",
                    "cohort", "retrospective", "prospective"
                ]
                
                has_clinical_terms = any(
                    term in title or term in abstract.lower()
                    for term in clinical_indicators
                )
                
                # For papers with clear clinical terms, skip LLM call
                if has_clinical_terms:
                    paper["llm_filter_confidence"] = 0.85
                    paper["llm_filter_reasoning"] = "Contains clinical terminology"
                    clinically_relevant.append(paper)
                    continue
                
                # Use LLM for uncertain papers
                prompt = CLINICAL_FILTER_PROMPT.format(
                    title=title,
                    abstract=abstract[:2000] if abstract else "No abstract available",
                    therapeutic_keywords=", ".join(keywords)
                )
                
                response = await asyncio.to_thread(llm.invoke, prompt)
                
                try:
                    result = json.loads(response)
                    if result.get("is_clinically_relevant", False):
                        paper["llm_filter_confidence"] = result.get("confidence", 0.5)
                        paper["llm_filter_reasoning"] = result.get("reasoning", "")
                        clinically_relevant.append(paper)
                except json.JSONDecodeError:
                    # If LLM response is not valid JSON, include paper with low confidence
                    paper["llm_filter_confidence"] = 0.4
                    paper["llm_filter_reasoning"] = "Parse error - included by default"
                    clinically_relevant.append(paper)
                    
            except Exception as e:
                # On error, include paper rather than lose it
                paper["llm_filter_confidence"] = 0.3
                paper["llm_filter_reasoning"] = f"Filter error: {str(e)}"
                clinically_relevant.append(paper)
                errors.append(f"Clinical filter error for paper: {str(e)}")
    
    return {
        "clinically_relevant_papers": clinically_relevant,
        "errors": errors,
        "status": "filtered"
    }


async def llm_analysis_node(state: PipelineState) -> Dict[str, Any]:
    """
    Node 4: Deep LLM analysis for clinical summary, study type, key outcome.
    """
    print("LangGraph Node Executed: llm_analysis_node")
    papers = state["clinically_relevant_papers"]
    errors = list(state.get("errors", []))
    
    if not papers:
        return {"analyzed_papers": [], "status": "analyzed"}
    
    llm = get_llm()
    analyzed = []
    
    # Limit to top 20 papers for deep analysis (cost/time management)
    papers_to_analyze = papers[:20]
    
    for paper in papers_to_analyze:
        try:
            title = paper.get("title", "No title")
            abstract = paper.get("abstract", "") or "No abstract available"
            journal = paper.get("journal", "Unknown")
            pub_date = paper.get("pub_date", "Unknown")
            
            prompt = PAPER_ANALYSIS_PROMPT.format(
                title=title,
                abstract=abstract[:3000],
                journal=journal,
                pub_date=pub_date
            )
            
            response = await asyncio.to_thread(llm.invoke, prompt)
            
            try:
                result = json.loads(response)
                paper["clinical_summary"] = result.get("clinical_summary", "")
                paper["study_type"] = result.get("study_type", "OTHER")
                paper["key_outcome"] = result.get("key_outcome", "")
                paper["ai_confidence_score"] = result.get("confidence_score", 0.5)
            except json.JSONDecodeError:
                # Fallback values
                paper["clinical_summary"] = f"Analysis of: {title[:100]}..."
                paper["study_type"] = "OTHER"
                paper["key_outcome"] = "See full paper for details"
                paper["ai_confidence_score"] = 0.3
            
            analyzed.append(paper)
            
        except Exception as e:
            paper["clinical_summary"] = "Analysis unavailable"
            paper["study_type"] = "OTHER"
            paper["key_outcome"] = "Error during analysis"
            paper["ai_confidence_score"] = 0.0
            analyzed.append(paper)
            errors.append(f"Analysis error for '{paper.get('title', 'unknown')[:50]}': {str(e)}")
    
    # Include remaining papers without deep analysis
    for paper in papers[20:]:
        paper["clinical_summary"] = "Not analyzed (batch limit)"
        paper["study_type"] = "OTHER"
        paper["key_outcome"] = "See abstract"
        paper["ai_confidence_score"] = 0.0
        analyzed.append(paper)
    
    return {
        "analyzed_papers": analyzed,
        "errors": errors,
        "status": "analyzed"
    }


async def scoring_node(state: PipelineState) -> Dict[str, Any]:
    """
    Node 5: Calculate Clinical Impact Score for each paper.
    """
    print("LangGraph Node Executed: scoring_node")
    papers = state["analyzed_papers"]
    keywords = state["keywords"]
    
    if not papers:
        return {"scored_papers": [], "status": "scored"}
    
    scored = []
    
    for paper in papers:
        # Calculate clinical impact score
        scores = calculate_clinical_impact(
            study_type=paper.get("study_type"),
            publication_year=paper.get("publication_year"),
            pub_date=paper.get("pub_date"),
            citation_count=paper.get("citation_count", 0),
            trial_phase=paper.get("trial_phase"),
            journal=paper.get("journal"),
            relevance_to_interest=paper.get("ai_confidence_score", 0.5),
            user_keywords=keywords,
            title=paper.get("title"),
            abstract=paper.get("abstract")
        )
        
        # Merge scores into paper
        paper.update(scores)
        scored.append(paper)
    
    # Sort by clinical impact score (descending)
    scored.sort(key=lambda x: x.get("clinical_impact_score", 0), reverse=True)
    
    return {
        "scored_papers": scored,
        "status": "scored"
    }


async def store_node(state: PipelineState) -> Dict[str, Any]:
    """
    Node 6: Store processed papers in the database.
    Uses new ai_processed_papers table.
    """
    print("LangGraph Node Executed: store_node")
    papers = state["scored_papers"]
    run_id = state["run_id"]
    errors = list(state.get("errors", []))
    
    stored_ids = []
    
    if not papers:
        return {"stored_paper_ids": [], "status": "stored"}
    
    try:
        async with AsyncSessionLocal() as db:
            # Get or create pipeline run record
            result = await db.execute(
                select(PipelineRun).where(PipelineRun.run_id == run_id)
            )
            pipeline_run = result.scalar_one_or_none()
            
            if not pipeline_run:
                pipeline_run = PipelineRun(
                    run_id=run_id,
                    user_id=state.get("user_id"),
                    keywords=state.get("keywords"),
                    therapeutic_areas=state.get("therapeutic_areas"),
                    status=PipelineStatus.RUNNING,
                    total_papers_fetched=len(state.get("collected_papers", [])),
                    unique_papers_after_dedup=len(state.get("deduplicated_papers", [])),
                    clinically_relevant_count=len(state.get("clinically_relevant_papers", [])),
                    source_counts=state.get("source_counts")
                )
                db.add(pipeline_run)
                await db.flush()
            
            # Store papers
            for paper_data in papers:
                try:
                    # Map study type string to enum
                    study_type_str = paper_data.get("study_type", "OTHER")
                    study_type = StudyType.OTHER
                    try:
                        study_type = StudyType[study_type_str.upper().replace(" ", "_")]
                    except (KeyError, AttributeError):
                        study_type = StudyType.OTHER
                    
                    processed_paper = AIProcessedPaper(
                        pipeline_run_id=pipeline_run.id,
                        doi=paper_data.get("doi"),
                        pmid=paper_data.get("pmid"),
                        pmc_id=paper_data.get("pmc_id"),
                        semantic_scholar_id=paper_data.get("source_id"),
                        source=paper_data.get("source", "unknown"),
                        source_url=paper_data.get("source_url"),
                        title=paper_data.get("title", "No title"),
                        abstract=paper_data.get("abstract"),
                        authors=paper_data.get("authors"),
                        journal=paper_data.get("journal"),
                        pub_date=paper_data.get("pub_date"),
                        publication_year=paper_data.get("publication_year"),
                        citation_count=paper_data.get("citation_count", 0),
                        trial_phase=paper_data.get("trial_phase"),
                        trial_status=paper_data.get("trial_status"),
                        nct_id=paper_data.get("nct_id"),
                        study_type=study_type,
                        clinical_summary=paper_data.get("clinical_summary"),
                        key_outcome=paper_data.get("key_outcome"),
                        ai_confidence_score=paper_data.get("ai_confidence_score", 0.0),
                        clinical_impact_score=paper_data.get("clinical_impact_score", 0.0),
                        study_type_weight=paper_data.get("study_type_weight", 0.0),
                        recency_score=paper_data.get("recency_score", 0.0),
                        citation_score=paper_data.get("citation_score", 0.0),
                        trial_phase_score=paper_data.get("trial_phase_score", 0.0),
                        journal_prestige_score=paper_data.get("journal_prestige_score", 0.0),
                        relevance_to_interest=paper_data.get("relevance_to_interest", 0.0),
                        is_clinically_relevant=paper_data.get("clinical_impact_score", 0) >= 50,
                        dedup_hash=paper_data.get("dedup_hash"),
                        analyzed_at=datetime.now()
                    )
                    
                    db.add(processed_paper)
                    await db.flush()
                    stored_ids.append(processed_paper.id)
                    
                except Exception as e:
                    errors.append(f"Store error for '{paper_data.get('title', 'unknown')[:30]}': {str(e)}")
            
            # Update pipeline run status
            pipeline_run.papers_stored = len(stored_ids)
            pipeline_run.completed_at = datetime.now()
            pipeline_run.status = PipelineStatus.COMPLETED
            pipeline_run.errors = errors if errors else None
            
            await db.commit()
            
    except Exception as e:
        errors.append(f"Database error: {str(e)}")
        return {
            "stored_paper_ids": stored_ids,
            "errors": errors,
            "status": "store_failed"
        }
    
    return {
        "stored_paper_ids": stored_ids,
        "errors": errors,
        "status": "stored"
    }


async def end_node(state: PipelineState) -> Dict[str, Any]:
    """
    Node 7: Finalize pipeline and prepare response.
    """
    return {
        "status": "completed"
    }


# ===========================
# Graph Construction
# ===========================
def build_intelligence_pipeline() -> StateGraph:
    """
    Build the LangGraph workflow for the intelligence pipeline.
    """
    # Create state graph
    workflow = StateGraph(PipelineState)
    
    # Add nodes
    workflow.add_node("collect_papers", collect_papers_node)
    workflow.add_node("debug_log", debug_node)
    workflow.add_node("deduplicate", deduplicate_node)
    workflow.add_node("clinical_filter", clinical_filter_node)
    workflow.add_node("llm_analysis", llm_analysis_node)
    workflow.add_node("scoring", scoring_node)
    workflow.add_node("store", store_node)
    workflow.add_node("end", end_node)
    
    # Define edges (sequential workflow)
    workflow.set_entry_point("collect_papers")
    workflow.add_edge("collect_papers", "debug_log")
    workflow.add_edge("debug_log", "deduplicate")
    workflow.add_edge("deduplicate", "clinical_filter")
    workflow.add_edge("clinical_filter", "llm_analysis")
    workflow.add_edge("llm_analysis", "scoring")
    workflow.add_edge("scoring", "store")
    workflow.add_edge("store", "end")
    workflow.add_edge("end", END)
    
    return workflow.compile()


# ===========================
# Main Entry Point
# ===========================
async def run_intelligence_pipeline(
    keywords: List[str],
    therapeutic_areas: List[str] = None,
    user_id: Optional[int] = None,
    max_papers_per_source: int = 10,
    days_back: int = 30
) -> Dict[str, Any]:
    """
    Run the complete Multi-Source Biomedical Intelligence Pipeline.
    
    Args:
        keywords: List of therapeutic/research keywords to search
        therapeutic_areas: Optional list of therapeutic areas of interest
        user_id: Optional user ID for personalization
        max_papers_per_source: Maximum papers to fetch from each source
        days_back: Look back period in days
    
    Returns:
        Dictionary with pipeline results including:
        - run_id: Unique identifier for this run
        - status: Final status
        - papers_count: Number of papers processed
        - top_papers: Top scored papers
        - source_breakdown: Papers per source
        - errors: Any errors encountered
    """
    run_id = str(uuid.uuid4())
    
    # Build and execute pipeline
    pipeline = build_intelligence_pipeline()
    
    initial_state: PipelineState = {
        "run_id": run_id,
        "keywords": keywords,
        "therapeutic_areas": therapeutic_areas or keywords,
        "user_id": user_id,
        "max_papers_per_source": max_papers_per_source,
        "days_back": days_back,
        "collected_papers": [],
        "source_counts": {},
        "deduplicated_papers": [],
        "clinically_relevant_papers": [],
        "analyzed_papers": [],
        "scored_papers": [],
        "stored_paper_ids": [],
        "errors": [],
        "status": "starting"
    }
    
    # Execute pipeline
    final_state = await pipeline.ainvoke(initial_state)
    
    # Prepare response
    scored_papers = final_state.get("scored_papers", [])
    top_papers = scored_papers[:10]  # Top 10 by clinical impact
    
    return {
        "run_id": run_id,
        "status": final_state.get("status", "unknown"),
        "statistics": {
            "total_collected": len(final_state.get("collected_papers", [])),
            "after_deduplication": len(final_state.get("deduplicated_papers", [])),
            "clinically_relevant": len(final_state.get("clinically_relevant_papers", [])),
            "fully_analyzed": len(final_state.get("analyzed_papers", [])),
            "stored": len(final_state.get("stored_paper_ids", []))
        },
        "source_breakdown": final_state.get("source_counts", {}),
        "top_papers": [
            {
                "title": p.get("title"),
                "doi": p.get("doi"),
                "pmid": p.get("pmid"),
                "source": p.get("source"),
                "clinical_impact_score": p.get("clinical_impact_score"),
                "study_type": p.get("study_type"),
                "clinical_summary": p.get("clinical_summary"),
                "key_outcome": p.get("key_outcome"),
                "url": p.get("source_url")
            }
            for p in top_papers
        ],
        "errors": final_state.get("errors", [])
    }
