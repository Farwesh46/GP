"""
Service for integrating with NCBI PubMed E-utilities API.
Handles searching and fetching papers with complete metadata.
"""
from typing import List, Optional, Dict
import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.pubmed import fetch_recent_pmids, fetch_details_for_pmids, PubMedPaper
from app.models import Paper


class PubMedService:
    """Service class for PubMed operations."""
    
    @staticmethod
    async def fetch_latest_papers(
        query: str, 
        max_results: int = 10,
        days_back: int = 1, # Default to 1 day for "Today"
        db_session: Optional[AsyncSession] = None
    ) -> List[Paper]:
        """
        Fetch papers published within the last N days.
        """
        try:
            # Step 1: Get PMIDs from PubMed with reldate
            pmids = await fetch_recent_pmids(query, max_results, reldate=days_back)
            
            if not pmids:
                return []
            
            # Step 2: Fetch full details for PMIDs
            pubmed_papers = await fetch_details_for_pmids(pmids)
            
            # Step 3: Convert to Paper models and store in DB
            papers = []
            seen_pmids = set()
            for pm_paper in pubmed_papers:
                if pm_paper.pmid in seen_pmids:
                    continue
                seen_pmids.add(pm_paper.pmid)
                
                paper = await PubMedService._create_or_update_paper(
                    pm_paper, 
                    db_session,
                    None # No search session ID for alerts
                )
                if paper:
                    papers.append(paper)
            
            if db_session:
                try:
                    await db_session.flush()
                except Exception as flush_err:
                    print(f"Flush notice (Latest Papers): {flush_err}")
                    # Usually means a concurrent insert, we ignore as it's just a sync
                    pass
            
            return papers
            
        except Exception as e:
            print(f"Error fetching latest papers: {e}")
            return []

    @staticmethod
    async def search_by_keywords(
        query: str, 
        max_results: int = 10,
        db_session: Optional[AsyncSession] = None,
        search_session_id: Optional[str] = None
    ) -> List[Paper]:
        """
        Search PubMed by keywords and store results in database with isolation.
        """
        try:
            # Step 1: Get PMIDs from PubMed
            pmids = await fetch_recent_pmids(query, max_results)
            
            if not pmids:
                return []
            
            # Step 2: Fetch full details for PMIDs
            pubmed_papers = await fetch_details_for_pmids(pmids)
            
            # Step 3: Convert to Paper models and store in DB
            papers = []
            seen_pmids = set()
            for pm_paper in pubmed_papers:
                # Local deduplication for the search batch
                if pm_paper.pmid in seen_pmids:
                    continue
                seen_pmids.add(pm_paper.pmid)
                
                paper = await PubMedService._create_or_update_paper(
                    pm_paper, 
                    db_session,
                    search_session_id
                )
                if paper:
                    papers.append(paper)
            
            if db_session:
                try:
                    await db_session.flush()
                except Exception as flush_err:
                    # If duplicate entry happens here due to concurrent search, 
                    # we should try to recover the existing paper object
                    print(f"Concurrent insert detected during flush: {flush_err}")
                    await db_session.rollback()
                    
                    # Re-fetch everything to ensure we have valid session objects
                    final_papers = []
                    for pm_item in pubmed_papers[:max_results]:
                        paper = await PubMedService._create_or_update_paper(
                            pm_item, db_session, search_session_id
                        )
                        if paper: final_papers.append(paper)
                    await db_session.flush()
                    return final_papers[:max_results]
            
            # Ensure we return EXACTLY what was requested or less if not enough found
            return papers[:max_results]
            
        except Exception as e:
            print(f"Error searching PubMed: {e}")
            raise
    
    @staticmethod
    async def fetch_by_pmid(
        pmid: str,
        db_session: Optional[AsyncSession] = None,
        search_session_id: Optional[str] = None
    ) -> Optional[Paper]:
        """
        Fetch a single paper by PMID.
        """
        try:
            # Fetch from PubMed
            pubmed_papers = await fetch_details_for_pmids([pmid])
            
            if not pubmed_papers:
                return None
            
            pm_paper = pubmed_papers[0]
            paper = await PubMedService._create_or_update_paper(
                pm_paper,
                db_session,
                search_session_id
            )
            
            if db_session:
                await db_session.flush()
            
            return paper
            
        except Exception as e:
            print(f"Error fetching PMID {pmid}: {e}")
            raise
    
    @staticmethod
    async def _create_or_update_paper(
        pubmed_paper: PubMedPaper,
        db_session: Optional[AsyncSession] = None,
        search_session_id: Optional[str] = None
    ) -> Paper:
        """
        Create or update a Paper record from PubMed data.
        """
        if db_session:
            # Check if exists
            result = await db_session.execute(
                select(Paper).where(Paper.pmid == pubmed_paper.pmid)
            )
            paper = result.scalar_one_or_none()
            
            if paper:
                # Update existing
                paper.title = pubmed_paper.title
                paper.abstract = pubmed_paper.abstract
                paper.journal = pubmed_paper.journal
                paper.pub_date = pubmed_paper.pub_date
                # Tag with current session to pull into results
                paper.search_session_id = search_session_id
            else:
                # Create new
                paper = Paper(
                    pmid=pubmed_paper.pmid,
                    title=pubmed_paper.title,
                    abstract=pubmed_paper.abstract,
                    journal=pubmed_paper.journal,
                    pub_date=pubmed_paper.pub_date,
                    is_relevant=False,
                    search_session_id=search_session_id
                )
                db_session.add(paper)
        else:
            # No DB session, just create object
            paper = Paper(
                pmid=pubmed_paper.pmid,
                title=pubmed_paper.title,
                abstract=pubmed_paper.abstract,
                journal=pubmed_paper.journal,
                pub_date=pubmed_paper.pub_date,
                is_relevant=False,
                search_session_id=search_session_id
            )
        
        return paper
