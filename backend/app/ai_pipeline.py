"""
Core AI pipeline for PubMed monitoring, analysis, and alerting.
"""
from __future__ import annotations
from sqlalchemy.future import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Paper
from app.pubmed import fetch_recent_pmids, fetch_details_for_pmids
from app.ollama_client import analyze_paper_with_llama
from app.emailer import send_research_alert
from app.stakeholders import get_stakeholder_type, get_alert_recipients

async def run_monitoring_pipeline(query: str, db: AsyncSession):
    """
    Executes the full automated monitoring cycle.
    1. Fetch latest PMIDs from PubMed.
    2. Filter against existing records in MySQL.
    3. Analyze and store new papers.
    4. Alert stakeholders for relevant papers.
    """
    print(f"Starting monitoring pipeline for query: {query}")
    
    # 1. Fetch PMIDs
    if query.isdigit() and len(query) >= 3:
        # Direct PMID search
        pmids = [query]
    else:
        # Topic search
        pmids = await fetch_recent_pmids(query, max_results=5)
    
    if not pmids:
        print("No papers found for this query.")
        return []

    # 2. Filter existing PMIDs
    stmt = select(Paper.pmid).where(Paper.pmid.in_(pmids))
    result = await db.execute(stmt)
    existing_pmids = set(result.scalars().all())
    
    new_pmids = [p for p in pmids if p not in existing_pmids]
    print(f"Found {len(new_pmids)} new papers to process out of {len(pmids)} fetched.")

    if not new_pmids:
        return []

    # 3. Fetch full details for new papers
    new_papers = await fetch_details_for_pmids(new_pmids)
    
    results = []
    for paper in new_papers:
        # AI Analysis (Llama 3.1)
        analysis = await analyze_paper_with_llama(paper.title, paper.abstract)
        
        # Safety check to avoid duplicate inserts
        check_stmt = select(Paper).where(Paper.pmid == paper.pmid)
        check_res = await db.execute(check_stmt)
        db_paper = check_res.scalar_one_or_none()
        
        if not db_paper:
            # Create Paper object
            db_paper = Paper(
                pmid=paper.pmid,
                title=paper.title,
                abstract=paper.abstract,
                journal=paper.journal,
                pub_date=paper.pub_date,
                ai_summary=analysis.get("summary"),
                ai_insight=analysis.get("why_it_matters", "") + "\n\n" + analysis.get("clinical_significance", ""), # Combined for legacy
                is_relevant=analysis.get("relevant", False),
                relevance_rating=analysis.get("relevance_rating", "Low"),
                confidence_score=analysis.get("confidence_score", 0.0),
                matching_rate=analysis.get("matching_rate", 0.0),
                why_it_matters=analysis.get("why_it_matters"),
                clinical_significance=analysis.get("clinical_significance"),
                research_impact=analysis.get("research_impact")
            )
            db.add(db_paper)
            try:
                await db.flush() # Get ID for mapping
            except:
                # Concurrent insert fallback
                await db.rollback()
                check_res = await db.execute(check_stmt)
                db_paper = check_res.scalar_one_or_none()
                if not db_paper: continue
        
        # 4. Handle Alerting if Relevant
        if db_paper.is_relevant:
            # Map to stakeholder domain
            field = get_stakeholder_type(query, paper.title, paper.abstract)
            recipients = get_alert_recipients(field) # This needs DB session if we make it dynamic
            
            # Send Email Alerts
            for email in recipients:
                await send_research_alert(
                    to_email=email,
                    stakeholder_field=field,
                    paper_data={
                        "title": paper.title,
                        "journal": paper.journal,
                        "pub_date": paper.pub_date,
                        "pmid": paper.pmid,
                        "url": paper.url,
                        "ai_summary": db_paper.ai_summary,
                        "why_it_matters": db_paper.why_it_matters,
                        "clinical_significance": db_paper.clinical_significance,
                        "research_impact": db_paper.research_impact
                    }
                )
        
        results.append(db_paper)
    
    await db.commit()
    return results
