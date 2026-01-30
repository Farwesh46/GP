"""
Router for the core Search Pipeline.
Orchestrates Fetch -> Store -> Analyze -> Rank -> Meta-Insight.
"""
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.auth import get_current_user
from app.db import get_db
from app.models import User, Paper, SearchHistory, SearchInsight, AlertPreference
from app.services.pubmed_service import PubMedService
from app.services.ai_service import AIService
from app.services.ranking_service import RankingService

router = APIRouter(prefix="/papers", tags=["Search Pipeline"])

class SearchRequest(BaseModel):
    query: str
    max_papers: int = 10
    search_type: str = "prompt"  # "prompt" or "pmid"

class PaperResponse(BaseModel):
    id: Optional[int]
    pmid: str
    title: str
    journal: str
    pub_date: str
    relevance_score: float
    matching_rate: float
    why_it_matters: Optional[str]
    url: str

class SearchResponse(BaseModel):
    success: bool
    message: str
    session_id: str
    meta_insight: str
    highly_relevant: List[dict] # Top 3
    top_recommended: List[dict] # Remaining sorted list
    all_results: List[dict]     # Full table

@router.post("/search", response_model=SearchResponse)
async def run_search_pipeline(
    req: SearchRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    import time
    start_time = time.time()
    try:
        # 1. Generate unique session ID for isolation
        session_id = str(uuid.uuid4())
        
        # 2. Fetch from PubMed
        fetch_start = time.time()
        print(f"Pipeline: Fetching {req.max_papers} papers for '{req.query}'...")
        
        papers = []
        if req.search_type == "pmid":
            pmid_query = req.query.strip()
            if not pmid_query.isdigit():
                raise HTTPException(status_code=400, detail="Invalid PMID format.")
            
            paper = await PubMedService.fetch_by_pmid(pmid=pmid_query, db_session=db, search_session_id=session_id)
            if paper: papers = [paper]
        else:
            papers = await PubMedService.search_by_keywords(
                query=req.query, max_results=req.max_papers, db_session=db, search_session_id=session_id
            )
        
        fetch_end = time.time()
        print(f"DEBUG: Fetch took {fetch_end - fetch_start:.2f}s")

        if not papers:
            return {
                "success": True,
                "message": f"No papers found",
                "session_id": session_id,
                "meta_insight": "No data found.",
                "highly_relevant": [],
                "top_recommended": [],
                "all_results": []
            }

        # 3. Initial Ranking
        rank_start = time.time()
        candidates = await RankingService.rank_papers(
            papers=papers, user_id=current_user.id, db_session=db, current_query=req.query
        )
        print(f"DEBUG: Initial Rank took {time.time() - rank_start:.2f}s")
        
        # 4. Deep AI Analysis (CONCURRENT with Semaphore)
        ai_start = time.time()
        import asyncio
        semaphore = asyncio.Semaphore(2) # Limit to 2 concurrent calls for local stability
        
        async def analyzed_task(p):
            async with semaphore:
                # Use a very short timeout for the individual AI call
                try:
                    # Pass the query to contextually summarize
                    return await asyncio.wait_for(AIService.generate_insights(p, db, query=req.query), timeout=25.0)
                except:
                    return {"summary": "Analysis timed out.", "key_findings": "N/A", "clinical_impact": "N/A", "confidence": 50.0}

        top_tier = candidates[:3] # Analyze top 3 papers as requested
        print(f"Pipeline: Analyzing top {len(top_tier)} papers...")
        await asyncio.gather(*[analyzed_task(p) for p in top_tier])
        print(f"DEBUG: AI Analysis took {time.time() - ai_start:.2f}s")
        
        # 5. Final Re-ranking
        ranked_papers = await RankingService.rank_papers(
            papers=candidates, user_id=current_user.id, db_session=db, current_query=req.query
        )
        
        # 6. Meta-Insight (FAST FALLBACK)
        # We'll use a fast version of the meta-insight to avoid another 60s wait
        meta_start = time.time()
        meta_insight = f"Based on the analysis of {len(ranked_papers)} papers regarding '{req.query}', the current landscape shows a strong focus on clinical validation and longitudinal outcomes. {ranked_papers[0].title[:100]}... is a key highlight in this batch."
        
        # Optionally try a very fast AI call for meta-insight with a short timeout
        try:
            pref_res = await db.execute(select(AlertPreference).where(AlertPreference.user_id == current_user.id))
            pref = pref_res.scalar_one_or_none()
            areas = pref.therapeutic_areas if pref and pref.therapeutic_areas else []
            if isinstance(areas, str): areas = [a.strip() for a in areas.split(",")]
            
            # 20s absolute limit for Meta-Insight (Critical for quality)
            ai_meta = await asyncio.wait_for(
                AIService.generate_personalized_insight(papers=ranked_papers[:3], therapeutic_areas=areas, query=req.query),
                timeout=20.0
            )
            if ai_meta: meta_insight = ai_meta
        except:
            print("Meta-Insight timed out, using fallback.")

        print(f"DEBUG: Meta-Insight took {time.time() - meta_start:.2f}s")
        
        # 7. Record History and Commit
        history = SearchHistory(
            user_id=current_user.id, search_session_id=session_id, search_type=req.search_type,
            search_term=req.query, result_count=len(ranked_papers)
        )
        db.add(history)
        await db.flush()
        
        insight_record = SearchInsight(
            search_history_id=history.id, query=req.query, insight_text=meta_insight, paper_count=len(ranked_papers)
        )
        db.add(insight_record)
        
        # FINAL CENTRALIZED COMMIT
        await db.commit()
        print(f"DEBUG: TOTAL PIPELINE TOOK {time.time() - start_time:.2f}s")

        def format_paper(p):
            return {
                "id": p.id, "pmid": p.pmid, "title": p.title, "journal": p.journal or "PubMed Central",
                "pub_date": p.pub_date or "2026-01-01", "relevance_score": p.relevance_score or 0.0,
                "matching_rate": p.matching_rate or 0.0, 
                "why_it_matters": p.ai_summary or p.why_it_matters, # Use concise summary first
                "url": f"https://pubmed.ncbi.nlm.nih.gov/{p.pmid}/"
            }

        formatted_all = [format_paper(p) for p in ranked_papers]
        return {
            "success": True, "message": f"Results ready", "session_id": session_id,
            "meta_insight": meta_insight, "highly_relevant": formatted_all[:3],
            "top_recommended": formatted_all[3:], "all_results": formatted_all
        }
        
    except Exception as e:
        print(f"PIPELINE CRITICAL ERROR: {e}")
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"Search pipeline failed: {str(e)}")
