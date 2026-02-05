"""
BioNova MCP Server (Fixed and Robust)
--------------------------------------
This module exposes the BioNova core services as tools via MCP.
Features absolute path imports, robust error handling, and Ollama fallback.
"""
import asyncio
import json
import os
import sys
from typing import List, Optional, Union

# 1. Setup Environment and Paths
DEBUG = True
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from fastmcp import FastMCP
from sqlalchemy import select

# BioNova Core Imports
from app.db import AsyncSessionLocal
from app.models import Paper, User
from app.services.pubmed_service import PubMedService
from app.services.ai_service import AIService
from app.services.ranking_service import RankingService

# Initialize MCP Server
mcp = FastMCP("BioNova Biomedical Intelligence", version="1.2.3")

@mcp.tool()
async def search_bionova_papers(query: str, max_results: int = 5) -> str:
    """
    Search for biomedical papers using BioNova's PubMed integration.
    This searches LIVE from PubMed and stores results in the local database.
    Argument 'query' must be a STRING.
    """
    # Fix: Handle case where MCP Inspector sends a dict for single-arg tools
    if isinstance(query, dict):
        query = query.get("query", "")
    
    if max_results > 10: max_results = 10
    
    async with AsyncSessionLocal() as session:
        try:
            sys.stderr.write(f"[MCP] Tool called: search_bionova_papers with query='{query}'\n")
            mcp_session_id = "mcp-direct-access"
            papers = await PubMedService.search_by_keywords(
                query=query, 
                max_results=max_results, 
                db_session=session, 
                search_session_id=mcp_session_id
            )
            
            if not papers:
                return "No papers found for this query in PubMed."

            ranked = await RankingService.rank_papers(
                papers=papers, 
                user_id=1, 
                db_session=session, 
                current_query=query
            )
            
            results = []
            for p in ranked:
                # RankingService adds 'relevance_score' attribute to the object
                score = getattr(p, "relevance_score", 0)
                results.append({
                    "pmid": p.pmid,
                    "title": p.title,
                    "journal": p.journal,
                    "date": p.pub_date,
                    "clinical_score": score,
                    "ai_summary": p.ai_summary[:200] + "..." if p.ai_summary else "Analysis pending..."
                })
                
            return json.dumps(results, indent=2)
            
        except Exception as e:
            return f"Error executing BioNova search: {str(e)}"

@mcp.tool()
async def cross_source_intelligence_scan(keywords: List[str], max_per_source: int = 3) -> str:
    """
    Perform a high-level scan across multiple biomedical sources (PubMed, Europe PMC, etc).
    Best for: Deep research when single source is insufficient.
    
    Args:
        keywords: A list of search terms (e.g., ["Lung Cancer", "Immunotherapy"])
        max_per_source: Max papers to fetch from each database.
    """
    from app.ai_intelligence_pipeline.tools import EuropePMCTool, ClinicalTrialsTool, SemanticScholarTool
    
    if isinstance(keywords, dict):
        keywords = keywords.get("keywords", [])
    
    if not isinstance(keywords, list):
        return "Error: Keywords must be a list of strings. Example: ['Lung Cancer', 'Drug']"
        
    search_query = " ".join(keywords)
    sys.stderr.write(f"[MCP] Tool called: cross_source_intelligence_scan with query='{search_query}'\n")
    
    tasks = [
        search_bionova_papers(search_query, max_results=max_per_source),
        EuropePMCTool()._arun(keywords=keywords, max_results=max_per_source),
        ClinicalTrialsTool()._arun(keywords=keywords, max_results=max_per_source),
        SemanticScholarTool()._arun(keywords=keywords, max_results=max_per_source)
    ]
    
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    combined = {
        "pubmed": results[0] if not isinstance(results[0], Exception) else str(results[0]),
        "europe_pmc": results[1] if not isinstance(results[1], Exception) else str(results[1]),
        "clinical_trials": results[2] if not isinstance(results[2], Exception) else str(results[2]),
        "semantic_scholar": results[3] if not isinstance(results[3], Exception) else str(results[3])
    }
    
    return json.dumps(combined, indent=2)

@mcp.tool()
async def get_clinical_insights(pmid: str) -> str:
    """
    Get detailed AI clinical insights for a specific paper by PMID.
    """
    if isinstance(pmid, dict):
        pmid = pmid.get("pmid", "")
        
    sys.stderr.write(f"[MCP] Tool called: get_clinical_insights for PMID {pmid}\n")
    async with AsyncSessionLocal() as session:
        try:
            result = await session.execute(select(Paper).where(Paper.pmid == pmid))
            paper = result.scalar_one_or_none()
            
            if not paper:
                paper = await PubMedService.fetch_by_pmid(pmid, session)
            
            if not paper:
                return f"Paper with PMID {pmid} could not be found."
            
            # Generate insights (AIService has internal fallbacks to Ollama)
            insights = await AIService.generate_insights(paper, session)
            
            # Tool-level absolute fallback: Check paper's stored analysis
            summary = insights.get("summary")
            if not summary or "unavailable" in summary.lower() or "progress" in summary.lower():
                if paper.ai_summary and len(paper.ai_summary) > 20:
                    summary = paper.ai_summary
            
            response = {
                "title": paper.title,
                "clinical_summary": summary,
                "key_findings": insights.get("key_findings") or paper.why_it_matters,
                "clinical_impact": insights.get("clinical_impact") or paper.clinical_significance,
                "confidence_score": insights.get("confidence") or paper.confidence_score
            }
            
            return json.dumps(response, indent=2)
            
        except Exception as e:
            return f"Error analyzing paper: {str(e)}"

@mcp.tool()
async def query_local_biomedical_knowledge(topic_keyword: str) -> str:
    """
    Query the LOCAL BioNova database for existing knowledge.
    """
    if isinstance(topic_keyword, dict):
        topic_keyword = topic_keyword.get("topic_keyword", "")

    sys.stderr.write(f"[MCP] Tool called: query_local_biomedical_knowledge for topic '{topic_keyword}'\n")
    async with AsyncSessionLocal() as session:
        try:
            stmt = select(Paper).where(
                (Paper.title.ilike(f"%{topic_keyword}%")) | 
                (Paper.abstract.ilike(f"%{topic_keyword}%"))
            ).order_by(Paper.created_at.desc()).limit(10)
            
            result = await session.execute(stmt)
            papers = result.scalars().all()
            
            if not papers:
                return f"No local knowledge found on '{topic_keyword}'. Suggest running 'search_bionova_papers'."
                
            summary = [f"Found {len(papers)} local papers on '{topic_keyword}':"]
            for p in papers:
                # Use confidence_score which exists on DB model instead of relevance_score
                score = getattr(p, "confidence_score", 0) or 0
                summary.append(f"- [{p.pmid}] {p.title} (Confidence: {score})")
                
            return "\n".join(summary)
            
        except Exception as e:
            return f"Error querying local DB: {str(e)}"

if __name__ == "__main__":
    mcp.run()
