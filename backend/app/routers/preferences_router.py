import asyncio
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_user, require_premium
from app.config import THERAPEUTIC_AREAS, ALERT_FREQUENCIES
from app.db import get_db, AsyncSessionLocal
from app.models import User, AlertPreference, AlertFrequency

router = APIRouter(prefix="/preferences", tags=["Preferences"])


# -----------------------------------------------------------------------------
# Pydantic Schemas
# -----------------------------------------------------------------------------

class TherapeuticArea(BaseModel):
    """Schema for therapeutic area option."""
    id: str
    name: str
    keywords: List[str]


class AlertFrequencyOption(BaseModel):
    """Schema for alert frequency option."""
    id: str
    name: str
    days: int


class PreferenceUpdate(BaseModel):
    """Schema for updating preferences."""
    frequency: str
    therapeutic_areas: List[str]
    is_active: bool


from datetime import datetime

class PreferenceResponse(BaseModel):
    """Schema for preference response."""
    frequency: str
    therapeutic_areas: List[str]
    is_active: bool
    last_alert_at: Optional[datetime] = None

    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


# -----------------------------------------------------------------------------
# Endpoints
# -----------------------------------------------------------------------------

@router.get("/therapeutic-areas", response_model=List[TherapeuticArea])
async def get_therapeutic_areas():
    """Get list of available therapeutic areas."""
    return THERAPEUTIC_AREAS


@router.get("/frequencies", response_model=List[AlertFrequencyOption])
async def get_frequencies():
    """Get list of available alert frequencies."""
    return ALERT_FREQUENCIES


@router.get("/me", response_model=PreferenceResponse)
async def get_my_preferences(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    """Get current user's alert preferences."""
    # Ensure preference record exists
    result = await session.execute(
        select(AlertPreference).where(AlertPreference.user_id == current_user.id)
    )
    pref = result.scalar_one_or_none()
    
    if not pref:
        # Create default if missing
        pref = AlertPreference(
            user_id=current_user.id,
            frequency=AlertFrequency.DAILY,
            therapeutic_areas=[],
            is_active=True
        )
        session.add(pref)
        await session.commit()
    
    return pref


@router.put("/me", response_model=PreferenceResponse)
async def update_my_preferences(
    update_data: PreferenceUpdate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_premium),
    session: AsyncSession = Depends(get_db)
):
    """Update via PUT /me (legacy support)"""
    return await save_preferences_internal(update_data, current_user, session, background_tasks)


@router.post("/save", response_model=PreferenceResponse)
async def save_preferences(
    update_data: PreferenceUpdate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_premium),
    session: AsyncSession = Depends(get_db)
):
    """
    Save Preferences and Trigger Real-Time Pipeline.
    """
    return await save_preferences_internal(update_data, current_user, session, background_tasks)


async def save_preferences_internal(
    update_data: PreferenceUpdate,
    current_user: User,
    session: AsyncSession,
    background_tasks: BackgroundTasks
):
    """
    Core Logic: Save to DB -> Fetch PubMed -> AI Summary -> Send Email.
    """
    print(f"DEBUG: Save Preferences for user={current_user.email}, data={update_data}")
    result = await session.execute(
        select(AlertPreference).where(AlertPreference.user_id == current_user.id)
    )
    pref = result.scalar_one_or_none()
    
    if not pref:
        pref = AlertPreference(user_id=current_user.id)
        session.add(pref)
    
    # Validation: Ensure frequency is valid
    try:
        freq_enum = AlertFrequency(update_data.frequency)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Invalid frequency"
        )
    
    # Validation: Filter valid therapeutic area IDs (resilient to stale DB data)
    valid_ids = {area["id"] for area in THERAPEUTIC_AREAS}
    filtered_areas = [a for a in update_data.therapeutic_areas if a in valid_ids]
            
    pref.frequency = freq_enum
    pref.therapeutic_areas = filtered_areas
    pref.is_active = update_data.is_active
    
    await session.commit()
    await session.refresh(pref)

    # ---------------------------------------------------------
    # REAL-TIME TRIGGER: Execute Pipeline in Background
    # ---------------------------------------------------------
    if pref.is_active and pref.therapeutic_areas:
        background_tasks.add_task(
            run_real_time_research_pipeline,
            user_id=current_user.id,
            user_email=current_user.email,
            area_ids=pref.therapeutic_areas
        )

    return pref


async def run_real_time_research_pipeline(user_id: int, user_email: str, area_ids: List[str]):
    """
    Background Task: Execute full research flow without blocking the user response.
    """
    async with AsyncSessionLocal() as session:
        try:
            # Resolve area IDs to names for search query
            keywords = [area["name"] for area in THERAPEUTIC_AREAS if area["id"] in area_ids]
            
            if keywords:
                search_query = " OR ".join(keywords)
                
                # Dynamic imports
                from app.services.pubmed_service import PubMedService
                from app.services.email_service import EmailService
                from app.services.ai_service import AIService
                
                print(f"Pipeline [BG]: Fetching papers for {user_email}...")
                papers = await PubMedService.fetch_latest_papers(
                    query=search_query, 
                    max_results=10, 
                    days_back=30,
                    db_session=session
                )
                
                if papers:
                    print(f"Pipeline [BG]: Generating AI Summaries for {len(papers)} papers...")
                    
                    paper_dicts = []
                    for p in papers:
                        summary = await AIService.generate_email_summary(p, session)
                        paper_dicts.append({
                            "title": p.title,
                            "journal": p.journal,
                            "pub_date": p.pub_date,
                            "pmid": p.pmid,
                            "ai_summary": summary
                        })
                    
                    # Send Email
                    print(f"Pipeline [BG]: Sending email to {user_email}...")
                    try:
                        await EmailService.send_research_alert(
                            user_email=user_email,
                            papers=paper_dicts,
                            therapeutic_areas=keywords
                        )
                        print(f"✅ Pipeline [BG]: Email alert sent successfully to {user_email}.")
                    except Exception as e:
                        print(f"❌ Pipeline [BG]: Failed to send email alert: {e}")
                        
        except Exception as e:
            print(f"❌ REAL-TIME PIPELINE ERROR (Background): {e}")
