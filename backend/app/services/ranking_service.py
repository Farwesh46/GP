import re
from typing import List, Optional, Set
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

# Pre-compile regex for speed
YEAR_RE = re.compile(r'(\d{4})')
STOP_WORDS = {'and', 'or', 'the', 'a', 'in', 'of', 'for', 'with', 'to'}

from app.models import Paper, User, AlertPreference


class RankingService:
    """Service for ranking papers based on multiple factors."""
    
    @staticmethod
    async def rank_papers(
        papers: List[Paper],
        user_id: int,
        db_session: AsyncSession,
        current_query: Optional[str] = None
    ) -> List[Paper]:
        """
        Rank papers based on relevance, recency, and confidence.
        
        Args:
            papers: List of papers to rank
            user_id: User ID for personalization
            db_session: Database session
            current_query: The active search query (if any)
            
        Returns:
            Sorted list of papers (highest rank first)
        """
        # Get user preferences
        result = await db_session.execute(
            select(AlertPreference).where(AlertPreference.user_id == user_id)
        )
        prefs = result.scalar_one_or_none()
        
        therapeutic_areas = []
        if prefs and prefs.therapeutic_areas:
            # Handle list or string
            if isinstance(prefs.therapeutic_areas, list):
                therapeutic_areas = prefs.therapeutic_areas
            elif isinstance(prefs.therapeutic_areas, str):
                therapeutic_areas = [area.strip() for area in prefs.therapeutic_areas.split(",") if area.strip()]
        
        # Calculate scores for each paper
        scored_papers = []
        for paper in papers:
            score = RankingService._calculate_score(paper, therapeutic_areas, current_query)
            paper.matching_rate = score  # Store score in paper (UI uses this)
            paper.relevance_score = score # Store for DB sort
            scored_papers.append((paper, score))
        
        # Sort by composite score (Relevance + others) as primary
        # Tie-breaker 1: AI Confidence (Rating) - PER USER REQUEST
        # Tie-breaker 2: Publication Date (Recency) - PER USER REQUEST
        def get_sort_date(p):
            try:
                match = YEAR_RE.search(str(p.pub_date or ""))
                return int(match.group(1)) if match else 0
            except:
                return 0

        # Sort key: (Pub Year, AI Confidence, Composite Score)
        # PER USER: "MUST BE SORT BY RECENT PUBLSIDE DATES AND RATUNG"
        scored_papers.sort(
            key=lambda x: (
                get_sort_date(x[0]),
                x[0].confidence_score or 0,
                x[1]
            ), 
            reverse=True
        )
        
        # Persist scores to DB
        try:
            await db_session.flush()
        except:
            pass
            
        return [paper for paper, score in scored_papers]
    
    @staticmethod
    def _calculate_score(
        paper: Paper, 
        therapeutic_areas: List[str],
        query: Optional[str] = None
    ) -> float:
        """
        Calculate composite score based on MANDATORY Stakeholder formula.
        
        Formula:
        score = (relevance * 0.35) + 
                (recency * 0.25) + 
                (journal_quality * 0.20) + 
                (abstract_strength * 0.10) + 
                (ai_confidence * 0.10)
        
        Normalization: All sub-scores are 0-100.
        """
        # Factor 1: Relevance (0-100)
        relevance = RankingService._calculate_relevance(paper, therapeutic_areas, query)
        
        # Factor 2: Recency (0-100)
        recency = RankingService._calculate_recency(paper)
        
        # Factor 3: Journal Quality (0-100)
        journal_quality = RankingService._calculate_journal_quality(paper)
        
        # Factor 4: Abstract Strength (0-100)
        abstract_strength = RankingService._calculate_abstract_strength(paper)
        
        # Factor 5: AI Confidence (0-100)
        # We use the paper's confidence score if it exists, otherwise default to 70
        # If it's a float 0.0-1.0, we scale it.
        raw_conf = paper.confidence_score if paper.confidence_score is not None else 70.0
        ai_confidence = raw_conf * 100.0 if raw_conf <= 1.0 else raw_conf
        
        # Weighted composite
        final_score = (
            (relevance * 0.35) +
            (recency * 0.25) +
            (journal_quality * 0.20) +
            (abstract_strength * 0.10) +
            (ai_confidence * 0.10)
        )
        
        return round(min(max(final_score, 0), 100), 2)

    @staticmethod
    def _calculate_relevance(
        paper: Paper, 
        therapeutic_areas: List[str], 
        query: Optional[str]
    ) -> float:
        """
        1️⃣ Relevance Score (0–100)
        (title_match * 0.5) + (abstract_match * 0.3) + (therapy_match * 0.2)
        """
        title = (paper.title or "").lower()
        abstract = (paper.abstract or "").lower()
        
        # Prepare tokens from query and therapeutic areas
        query_tokens = set(query.lower().split()) if query else set()
        query_tokens = query_tokens - STOP_WORDS
        
        therapy_tokens = set()
        for area in therapeutic_areas:
            therapy_tokens.update(area.lower().split())
        therapy_tokens = therapy_tokens - STOP_WORDS
        
        # 1. Title Match (0-100)
        title_match = 0.0
        if query_tokens:
            matches = sum(1 for token in query_tokens if token in title)
            title_match = (matches / len(query_tokens)) * 100
        else:
            # If no query, check therapy areas in title
            if therapy_tokens:
               matches = sum(1 for token in therapy_tokens if token in title)
               title_match = (matches / len(therapy_tokens)) * 100
        
        # 2. Abstract Match (0-100)
        abstract_match = 0.0
        if query_tokens:
            matches = sum(1 for token in query_tokens if token in abstract)
            # Abstract match is softer, if ANY keywords appear it's good
            abstract_match = min((matches / len(query_tokens)) * 100, 100)
        else:
             if therapy_tokens:
               matches = sum(1 for token in therapy_tokens if token in abstract)
               abstract_match = min((matches / len(therapy_tokens)) * 100, 100)

        # 3. Therapy Match (0-100) - Does paper match user's PREFERENCES?
        # Even if query is different, this adds points for general interest
        therapy_match = 0.0
        if therapy_tokens:
            matches = sum(1 for token in therapy_tokens if token in title or token in abstract)
            if matches > 0:
                therapy_match = 100.0 if matches >= 2 else 50.0
        else:
            therapy_match = 50.0 # Neutral if no prefs
            
        return (title_match * 0.5) + (abstract_match * 0.3) + (therapy_match * 0.2)

    @staticmethod
    def _calculate_recency(paper: Paper) -> float:
        """
        2️⃣ Recency Score (0–100)
        < 1 year	100
        1–2 years	85
        2–5 years	65
        5–10 years	40
        >10 years	15
        """
        if not paper.pub_date:
            return 50.0 # Default
            
        try:
             # Robust Date Parsing (Regex + Formats)
            pub_date_str = str(paper.pub_date)
            # Regex for Year
            year_match = YEAR_RE.search(pub_date_str)
            if year_match:
                year = int(year_match.group(1))
                pub_date = datetime(year, 1, 1) # Default to Jan 1
                
                # Try to refine with month
                months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
                for idx, m in enumerate(months):
                    if m in pub_date_str:
                        pub_date = datetime(year, idx + 1, 1)
                        break
            else:
                 return 50.0
            
            if not pub_date: return 50.0

            # Calculate Age
            days_old = (datetime.now() - pub_date).days
            
            if days_old <= 365:
                return 100.0
            elif days_old <= 730: # 2 years
                return 85.0
            elif days_old <= 1825: # 5 years
                return 65.0
            elif days_old <= 3650: # 10 years
                return 40.0
            else:
                return 15.0
                
        except:
            return 50.0

    @staticmethod
    def _calculate_journal_quality(paper: Paper) -> float:
        """
        3️⃣ Journal Quality Score (0–100)
        Nature / Science / NEJM / Lancet	100
        High-impact medical journal	85
        Peer-reviewed journal	65
        Conference / unknown	40
        """
        if not paper.journal:
            return 40.0
            
        journal = paper.journal.lower()
        
        tier_1 = ['nature', 'science', 'nejm', 'new england journal', 'lancet', 'cell', 'jama', 'bmj']
        tier_2 = ['blood', 'cancer', 'circulation', 'immunity', 'gastroenterology', 'journal of clinical oncology', 'oncogene']
        tier_3 = ['plos', 'frontiers', 'scientific reports', 'journal', 'archives', 'annals'] # Generic peer review indicators
        
        if any(j in journal for j in tier_1):
            return 100.0
        if any(j in journal for j in tier_2):
            return 85.0
        if any(j in journal for j in tier_3):
            return 65.0
            
        return 40.0

    @staticmethod
    def _calculate_abstract_strength(paper: Paper) -> float:
        """
        4️⃣ Abstract Strength (0–100)
        (has_methods + has_results + has_clinical_terms) / 3 * 100
        """
        if not paper.abstract:
            return 0.0
            
        text = paper.abstract.lower()
        
        has_methods = any(w in text for w in ['method', 'methodology', 'study design', 'participants', 'cohort'])
        has_results = any(w in text for w in ['result', 'finding', 'outcome', 'observed', 'data showed'])
        has_clinical = any(w in text for w in ['clinical', 'patient', 'treatment', 'therapy', 'efficacy', 'safety', 'trial'])
        
        score = 0
        if has_methods: score += 1
        if has_results: score += 1
        if has_clinical: score += 1
        
        return (score / 3) * 100.0
