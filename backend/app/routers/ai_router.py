"""
Router for AI features (Summaries, Analysis).
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_user, require_premium
from app.db import get_db
from app.models import Paper, User
from app.services.ai_service import AIService

router = APIRouter(prefix="/ai", tags=["AI Features"])


class SummaryResponse(BaseModel):
    summary: str
    type: str
    cached: bool
    rating: Optional[float] = None
    why_it_matters: Optional[str] = None


@router.get("/paper/{pmid}/summary", response_model=SummaryResponse)
async def get_paper_summary(
    pmid: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Get AI summary for a paper (Phi-3 ONLY).
    """
    # Force type to phi3
    type = "phi3"

    # Find paper
    result = await session.execute(select(Paper).where(Paper.pmid == pmid))
    paper = result.scalar_one_or_none()
    
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")

    # Get Summary (Standard generation)
    content = await AIService.get_or_create_summary(session, paper, type)
    
    # Also attach premium insights if available or if user is premium
    insights = None
    if current_user.role == "premium":
        insights = await AIService.get_or_create_premium_insights(session, paper)
    
    return {
        "summary": content,
        "type": type,
        "cached": True,
        "rating": insights["rating"] if insights else None,
        "why_it_matters": insights["why_it_matters"] if insights else None
    }

@router.get("/recommendations")
async def get_ai_recommendations(
    query: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Get top AI-recommended papers for the current premium user.
    Context Logic:
    1. Direct 'query' param (if user is actively searching)
    2. Latest SearchHistory (if user recently searched)
    3. Therapeutic Areas (default preference)
    4. Fallback: "Clinical Review" general search
    """
    if current_user.role != "premium":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="AI recommendations are a premium feature."
        )

    # 1. Resolve Context (Query vs History vs Prefs)
    active_query = query
    
    if not active_query:
        # Check latest search history
        from app.models import SearchHistory
        # Import desc
        from sqlalchemy import desc
        
        hist_res = await session.execute(
            select(SearchHistory)
            .where(SearchHistory.user_id == current_user.id)
            .order_by(desc(SearchHistory.created_at))
            .limit(1)
        )
        latest_search = hist_res.scalar_one_or_none()
        if latest_search:
            active_query = latest_search.query_text

    # 2. Strategy: Fetch Candidates based on context
    candidates = []
    
    from app.services.pubmed_service import PubMedService
    from app.services.ranking_service import RankingService
    
    if active_query:
        # Fetch fresh based on query (ensure dynamic)
        # We try to get more candidates to rank
        candidates = await PubMedService.search_by_keywords(active_query, max_results=15, db_session=session)
    else:
        # Use Therapeutic Areas
        from app.models import AlertPreference
        pref_res = await session.execute(
            select(AlertPreference).where(AlertPreference.user_id == current_user.id)
        )
        pref = pref_res.scalar_one_or_none()
        
        if pref and pref.therapeutic_areas:
            areas = pref.therapeutic_areas.split(",") if isinstance(pref.therapeutic_areas, str) else []
            area_query = " OR ".join(areas)
            candidates = await PubMedService.search_by_keywords(area_query, max_results=15, db_session=session)
        else:
            # Absolute Fallback
            candidates = await PubMedService.search_by_keywords("clinical review[Publication Type] AND 2024:2026[dp]", max_results=10, db_session=session)
            
    # 3. Rank Candidates with Formula
    # We pass 'active_query' so the RankingService can calculate "Relevance" score properly
    ranked_papers = await RankingService.rank_papers(candidates, current_user.id, session, current_query=active_query)
    
    # 4. Return Top 5
    return ranked_papers[:5]

