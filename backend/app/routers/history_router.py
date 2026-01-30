"""
Router for user history tracking (searches and viewed papers).
"""
from typing import List, Optional
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_user
from app.db import get_db
from app.models import User, SearchHistory, ViewHistory, Paper

router = APIRouter(prefix="/history", tags=["User History"])


# -----------------------------------------------------------------------------
# Pydantic Schemas
# -----------------------------------------------------------------------------

class SearchHistoryResponse(BaseModel):
    """Schema for search history item."""
    id: int
    search_type: str
    search_term: str
    result_count: int
    created_at: datetime

    class Config:
        from_attributes = True


class ViewHistoryResponse(BaseModel):
    """Schema for view history item."""
    id: int
    pmid: str
    paper_title: Optional[str]
    viewed_at: datetime

    class Config:
        from_attributes = True


class RecordSearchRequest(BaseModel):
    """Schema for recording a search."""
    search_type: str  # "prompt" or "pmid"
    search_term: str
    result_count: int = 0


class RecordViewRequest(BaseModel):
    """Schema for recording a paper view."""
    pmid: str
    paper_title: Optional[str] = None


# -----------------------------------------------------------------------------
# Endpoints
# -----------------------------------------------------------------------------

@router.get("/searches", response_model=List[SearchHistoryResponse])
async def get_search_history(
    limit: int = Query(default=10, le=50),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Get user's search history (most recent first).
    """
    stmt = (
        select(SearchHistory)
        .where(SearchHistory.user_id == current_user.id)
        .order_by(desc(SearchHistory.created_at))
        .limit(limit)
    )
    result = await session.execute(stmt)
    return result.scalars().all()


@router.post("/searches")
async def record_search(
    data: RecordSearchRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Record a new search in user's history.
    """
    search_record = SearchHistory(
        user_id=current_user.id,
        search_type=data.search_type,
        search_term=data.search_term,
        result_count=data.result_count
    )
    session.add(search_record)
    await session.commit()
    return {"message": "Search recorded"}


@router.get("/viewed-papers", response_model=List[ViewHistoryResponse])
async def get_viewed_papers(
    limit: int = Query(default=10, le=50),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Get user's recently viewed papers.
    """
    stmt = (
        select(ViewHistory)
        .where(ViewHistory.user_id == current_user.id)
        .order_by(desc(ViewHistory.viewed_at))
        .limit(limit)
    )
    result = await session.execute(stmt)
    return result.scalars().all()


@router.post("/viewed-papers")
async def record_paper_view(
    data: RecordViewRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Record that a user viewed a specific paper.
    """
    # Check if already viewed recently (within last hour) to avoid duplicates
    one_hour_ago = datetime.utcnow() - timedelta(hours=1)
    stmt = select(ViewHistory).where(
        ViewHistory.user_id == current_user.id,
        ViewHistory.pmid == data.pmid,
        ViewHistory.viewed_at >= one_hour_ago
    )
    result = await session.execute(stmt)
    existing = result.scalar_one_or_none()
    
    if existing:
        # Update the timestamp
        existing.viewed_at = datetime.utcnow()
    else:
        # Create new record
        view_record = ViewHistory(
            user_id=current_user.id,
            pmid=data.pmid,
            paper_title=data.paper_title
        )
        session.add(view_record)
    
    await session.commit()
    return {"message": "View recorded"}


@router.delete("/searches")
async def clear_search_history(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Clear user's entire search history.
    """
    from sqlalchemy import delete
    stmt = delete(SearchHistory).where(SearchHistory.user_id == current_user.id)
    await session.execute(stmt)
    await session.commit()
    return {"message": "Search history cleared"}
