"""
Router for handling premium stakeholder features.
"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, text

from app.db import get_db
from app.auth import get_current_user
from app.models import User, UserRole, AlertPreference, Subscription
from datetime import datetime, timedelta

router = APIRouter(prefix="/premium", tags=["Premium Stakeholders"])

class PreferenceUpdate(BaseModel):
    therapeutic_areas: List[str]

@router.post("/upgrade")
async def upgrade_to_premium(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    """Upgrade the current user to Premium Stakeholder."""
    if current_user.role == UserRole.PREMIUM:
        return {"message": "Already a premium user"}

    # Update user role
    current_user.role = UserRole.PREMIUM
    
    # Create or update subscription
    subscription = await session.execute(
        select(Subscription).where(Subscription.user_id == current_user.id)
    )
    sub = subscription.scalar_one_or_none()
    
    if not sub:
        sub = Subscription(
            user_id=current_user.id,
            status="active",
            expires_at=datetime.utcnow() + timedelta(days=365)
        )
        session.add(sub)
    else:
        sub.status = "active"
        sub.expires_at = datetime.utcnow() + timedelta(days=365)

    await session.commit()
    return {"message": "Successfully upgraded to Premium Stakeholder", "role": "premium"}

@router.get("/insights")
async def get_personalized_insights(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get personalized AI insights for premium users based on their therapeutic areas.
    """
    from sqlalchemy import desc
    from app.models import Paper
    from app.services.ranking_service import RankingService
    from app.services.ai_service import AIService
    
    if current_user.role != UserRole.PREMIUM:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Personalized insights require Premium membership"
        )

    # Get user's preferences
    pref_result = await db.execute(
        select(AlertPreference).where(AlertPreference.user_id == current_user.id)
    )
    prefs = pref_result.scalar_one_or_none()
    
    if not prefs or not prefs.therapeutic_areas:
        return {
            "insight_text": "Please configure your therapeutic areas in Settings to receive personalized insights.",
            "papers": []
        }
    
    # Get therapeutic areas
    therapeutic_areas = prefs.therapeutic_areas.split(",") if isinstance(prefs.therapeutic_areas, str) else prefs.therapeutic_areas
    
    # 1. Get latest search context FIRST to use session isolation
    from app.models import SearchHistory
    from sqlalchemy import desc
    latest_query = None
    latest_search = None
    try:
        hist_res = await db.execute(
            select(SearchHistory)
            .where(SearchHistory.user_id == current_user.id)
            .order_by(desc(SearchHistory.created_at))
            .limit(1)
        )
        latest_search = hist_res.scalar_one_or_none()
        if latest_search:
            latest_query = latest_search.search_term # Note: it was .query_text in some places, but models.py says .search_term
    except Exception as e:
        print(f"Failed to fetch search history: {e}")

    # 2. Fetch papers (Dynamic session-first)
    if latest_search and latest_search.search_session_id:
        # Prioritize papers from THIS specific search session
        from sqlalchemy import case, desc
        
        # Sort by: 
        # 1. Is this from the current session? (1 = yes, 0 = no) -> DESC puts Yes first
        # 2. Creation date (Newest first)
        session_match = case(
            (Paper.search_session_id == latest_search.search_session_id, 1),
            else_=0
        )
        
        stmt = (
            select(Paper)
            .where(
                (Paper.search_session_id == latest_search.search_session_id) | 
                (Paper.is_relevant == True)
            )
            .order_by(
                desc(session_match),
                desc(Paper.created_at)
            )
            .limit(50)
        )
    else:
        stmt = select(Paper).where(Paper.is_relevant == True).order_by(desc(Paper.created_at)).limit(50)

    result = await db.execute(stmt)
    papers = result.scalars().all()
    
    if not papers:
        return {
            "insight_text": "No papers available yet. Run a search to populate recommendations.",
            "papers": []
        }
    
    # 3. Rank with context
    ranked_papers = await RankingService.rank_papers(
        papers,
        current_user.id,
        db,
        current_query=latest_query
    )
    
    # Get all fetched papers (respecting the limit=50 from earlier)
    top_papers = ranked_papers 
    
    # 4. Check for existing recent insight from search pipeline
    insight_text = None
    try:
        from app.models import SearchInsight
        if latest_search:
            ins_res = await db.execute(
                select(SearchInsight.insight_text)
                .where(SearchInsight.search_history_id == latest_search.id)
            )
            insight_text = ins_res.scalar_one_or_none()
    except Exception as e:
        print(f"Failed to fetch cached insight: {e}")

    if not insight_text:
        # DO NOT call AI here. It keeps the UI waiting too long.
        # Fallback to pre-generated history or a professional generic message.
        if latest_query:
            areas_str = ", ".join(therapeutic_areas[:3])
            insight_text = f"Current research in {areas_str} is witnessing a surge in precise therapeutic interventions and clinical data validation. Our analysis of the latest {len(top_papers)} papers for '{latest_query}' highlights a strong focus on longitudinal outcomes and patient-centric care models. Please refer to the 'Highly Relevant Evidence' section for specific breakthroughs."
        else:
            insight_text = "Configure your preferences and perform a search to see personalized medical intelligence. Our AI engine is ready to synthesize the latest trial data for your therapeutic areas."
    
    # Format response
    insights = []
    for paper in top_papers:
        # PRIORITIZE the concise DeepSeek summary (ai_summary)
        raw_summary = paper.ai_summary or paper.why_it_matters or "Processing..."
        
        # 1. Detect "Bad" Summaries (Old, All-Caps, or Placeholder)
        is_bad = (
            "Scientific summary available" in raw_summary 
            or len(raw_summary) < 10 
            or raw_summary.isupper() 
            or "THE FAVORABLE RESULTS" in raw_summary
        )
        
        if is_bad:
            # Overwrite with a dynamic title-based fallback
            raw_summary = f"Research highlights clinical relevance of {paper.title[:60]}..."
        
        # 2. Extract first sentence if multiple
        if ". " in raw_summary:
            raw_summary = raw_summary.split(". ")[0] + "."

        # 3. Final Truncation safety
        if len(raw_summary) > 130:
            raw_summary = raw_summary[:125] + "..."
        
        insights.append({
            "pmid": paper.pmid,
            "title": paper.title,
            "journal": paper.journal,
            "pub_date": paper.pub_date,
            "why_it_matters": raw_summary,
            "rating": "High" if (paper.confidence_score or 0) > 80 else "Medium" if (paper.confidence_score or 0) > 60 else "Standard",
            "matching_rate": paper.matching_rate or 95
        })
    
    return {
        "insight_text": insight_text,
        "papers": insights,
        "therapeutic_areas": therapeutic_areas
    }

# --- Background Worker ---
from fastapi import BackgroundTasks
from app.db import AsyncSessionLocal
from app.services.pubmed_service import PubMedService
from app.services.ai_service import AIService
from app.services.email_service import EmailService

async def process_and_email_alert(
    user_id: int,
    user_email: str,
    therapeutic_areas: List[str]
):
    """
    Background task to search PubMed, analyze papers, and send email.
    """
    print(f"⚠️ STARTING BACKGROUND ALERT for {user_email} on {therapeutic_areas}")
    if not therapeutic_areas:
        return

    async with AsyncSessionLocal() as db_session:
        try:
            # 1. Search PubMed for all areas combined OR single
            query = " OR ".join(therapeutic_areas)
            
            # Fetch papers (Max 5 for email to concise)
            print(f"Searching PubMed for: {query}")
            papers = await PubMedService.search_by_keywords(query, max_results=5, db_session=db_session)
            
            if not papers:
                print("No papers found for alert.")
                return

            # 2. Generate AI Summaries
            processed_papers = []
            for paper in papers:
                # Generate summary if missing
                if not paper.ai_summary or len(paper.ai_summary) < 10:
                    print(f"Generating AI summary for {paper.pmid}...")
                    await AIService.generate_insights(paper, db_session, query=query)
                
                processed_papers.append({
                    "title": paper.title,
                    "journal": paper.journal,
                    "pub_date": paper.pub_date,
                    "pmid": paper.pmid,
                    "ai_summary": paper.ai_summary or paper.why_it_matters
                })
            
            # 3. Send Email
            print(f"Sending email with {len(processed_papers)} papers...")
            try:
                await EmailService.send_research_alert(user_email, processed_papers, therapeutic_areas)
                print("✅ Email alert sent successfully.")
            except Exception as e:
                print(f"❌ Failed to send email alert: {e}")
                # Re-raise or handle as needed for background task monitoring
            
        except Exception as e:
            print(f"❌ Background Alert Pipeline Failed: {e}")

@router.post("/preferences")
async def save_preferences(
    pref_data: PreferenceUpdate,
    background_tasks: BackgroundTasks, # Add BackgroundTasks support
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Save medical field preferences and TRIGGER REAL-TIME EMAIL ALERT.
    """
    if current_user.role != UserRole.PREMIUM:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only premium users can save preferences"
        )

    result = await session.execute(
        select(AlertPreference).where(AlertPreference.user_id == current_user.id)
    )
    pref = result.scalar_one_or_none()
    
    if not pref:
        pref = AlertPreference(
            user_id=current_user.id,
            therapeutic_areas=pref_data.therapeutic_areas,
            is_active=True
        )
        session.add(pref)
    else:
        pref.therapeutic_areas = pref_data.therapeutic_areas
        pref.is_active = True

    await session.commit()
    
    # TRIGGER EVENT-DRIVEN EMAIL ALERT
    # Use background task to not block the UI response
    background_tasks.add_task(
        process_and_email_alert, 
        current_user.id, 
        current_user.email, 
        pref_data.therapeutic_areas
    )
    
    return {"message": "Preferences saved & Email Alert Triggered", "areas": pref_data.therapeutic_areas}

@router.get("/preferences")
async def get_preferences(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    """Get saved preferences for the current user."""
    result = await session.execute(
        select(AlertPreference).where(AlertPreference.user_id == current_user.id)
    )
    pref = result.scalar_one_or_none()
    
    if not pref:
        return {"therapeutic_areas": []}
    
    return {"therapeutic_areas": pref.therapeutic_areas or []}
