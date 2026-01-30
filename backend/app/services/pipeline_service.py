"""
Pipeline service that orchestrates the daily monitoring workflow.
Fetches, deduplicates, classifies, summarizes, and alerts.
"""
import asyncio
from datetime import datetime
from typing import List, Dict

from sqlalchemy import select
from sqlalchemy.orm import selectinload
import httpx

from app.config import get_settings, THERAPEUTIC_AREAS
from app.db import AsyncSessionLocal
from app.models import (
    User, Paper, Subscription, SubscriptionStatus, 
    AlertPreference, AlertHistory, EmailStatus, UserRole
)
from app.pubmed import fetch_recent_pmids, fetch_details_for_pmids
from app.services.ai_service import AIService
from app.services.email_service import EmailService
from app.ollama_client import classify_relevance

settings = get_settings()

class PipelineService:
    """Orchestrates the scientific literature monitoring pipeline."""

    @staticmethod
    async def run_pipeline():
        """Main entry point for the daily pipeline."""
        print(f"[{datetime.utcnow()}] Starting Daily Research Monitoring Pipeline...")
        
        async with AsyncSessionLocal() as session:
            # 1. FETCH & PROCESS NEW PAPERS FOR ALL CONFIGURED AREAS
            # -----------------------------------------------------------------
            new_papers_count = 0
            
            # Step 1: Search for all active therapeutic areas in our system config
            for area in THERAPEUTIC_AREAS:
                query = " OR ".join(area["keywords"])
                print(f"Pipeline: Searching PubMed for '{area['name']}'...")
                
                try:
                    # Fetch PMIDs from last 24h (approx)
                    pmids = await fetch_recent_pmids(query=query, max_results=10)
                    if not pmids: continue
                        
                    # Deduplicate with DB
                    result = await session.execute(select(Paper.pmid).where(Paper.pmid.in_(pmids)))
                    existing_pmids = set(r[0] for r in result.fetchall())
                    new_pmids = [p for p in pmids if p not in existing_pmids]
                    
                    if not new_pmids: continue
                        
                    # Fetch & Analyze
                    fetched_papers = await fetch_details_for_pmids(new_pmids)
                    for p in fetched_papers:
                        # Safety check to avoid duplicate inserts if overlapping areas process same PMID
                        check_stmt = select(Paper).where(Paper.pmid == p.pmid)
                        check_res = await session.execute(check_stmt)
                        db_paper = check_res.scalar_one_or_none()
                        
                        if not db_paper:
                            db_paper = Paper(
                                pmid=p.pmid,
                                title=p.title,
                                abstract=p.abstract,
                                journal=p.journal,
                                pub_date=p.pub_date,
                                is_relevant=True
                            )
                            session.add(db_paper)
                            try:
                                await session.flush()
                            except:
                                # Fallback: Re-query as it might have been added concurrently
                                await session.rollback()
                                check_res = await session.execute(check_stmt)
                                db_paper = check_res.scalar_one_or_none()
                                if not db_paper: continue # Should not happen, but safety first
                        
                        # Generate AI Metadata
                        await AIService.generate_insights(db_paper, session)
                        new_papers_count += 1
                        
                except Exception as e:
                    print(f"Pipeline Error for area {area['name']}: {e}")
            
            await session.commit()
            print(f"Pipeline: Ingestion complete. {new_papers_count} new papers added.")

            # 2. MATCH & ALERT PREMIUM USERS
            # -----------------------------------------------------------------
            # Find users with 'PREMIUM' role and active alerts
            user_stmt = select(User).where(User.role == UserRole.PREMIUM)
            u_res = await session.execute(user_stmt)
            premium_users = u_res.scalars().all()
            
            if not premium_users:
                print("Pipeline: No premium users found for alerting.")
                return

            for user in premium_users:
                # Get preferences
                pref_stmt = select(AlertPreference).where(
                    AlertPreference.user_id == user.id, 
                    AlertPreference.is_active == True
                )
                pref_res = await session.execute(pref_stmt)
                pref = pref_res.scalar_one_or_none()
                
                if not pref or not pref.therapeutic_areas:
                    continue

                areas = pref.therapeutic_areas
                if isinstance(areas, str): areas = [a.strip() for a in areas.split(",")]
                
                # Find new relevant papers matching user's areas (created in last 24h)
                # For simplicity, we search for papers added in this run that match keywords
                match_limit = 5
                matches = []
                
                # Convert areas to keyword set for matching
                user_keywords = set()
                for a in areas: user_keywords.update(a.lower().split())

                # Query papers added recently
                papers_stmt = select(Paper).where(Paper.is_relevant == True).order_by(Paper.created_at.desc()).limit(20)
                p_res = await session.execute(papers_stmt)
                candidates = p_res.scalars().all()

                for paper in candidates:
                    text = (paper.title + " " + (paper.abstract or "")).lower()
                    if any(kw in text for kw in user_keywords):
                        matches.append(paper)
                        if len(matches) >= match_limit: break

                if matches:
                    print(f"Pipeline: Sending alert to {user.email} with {len(matches)} papers.")
                    paper_data = [{
                        "title": m.title,
                        "url": f"https://pubmed.ncbi.nlm.nih.gov/{m.pmid}/",
                        "journal": m.journal,
                        "pub_date": m.pub_date,
                        "summary": m.ai_summary or "Research overview available online.",
                        "insight": m.why_it_matters or "Critical medical discovery."
                    } for m in matches]
                    
                    try:
                        await EmailService.send_alert_email(user.email, user.full_name, paper_data, areas)
                    except Exception as e:
                        print(f"Alert Failure for {user.email}: {e}")

        print(f"[{datetime.utcnow()}] Pipeline execution finished.")
