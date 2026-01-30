"""
Clinical Impact Scoring Algorithm
Computes a 0-100 Clinical Impact Score for biomedical papers.
"""
from __future__ import annotations
from datetime import datetime
from typing import Optional, Dict
from enum import Enum

# Study Type Weights (higher = more clinical impact)
STUDY_TYPE_WEIGHTS: Dict[str, float] = {
    "META_ANALYSIS": 1.0,
    "SYSTEMATIC_REVIEW": 0.95,
    "RCT": 0.90,
    "RANDOMIZED_CONTROLLED_TRIAL": 0.90,
    "CLINICAL_TRIAL": 0.85,
    "OBSERVATIONAL": 0.65,
    "CASE_STUDY": 0.50,
    "PRECLINICAL": 0.40,
    "REVIEW": 0.60,
    "COMMENTARY": 0.30,
    "OTHER": 0.35
}

# Trial Phase Weights (higher phase = more clinical impact)
TRIAL_PHASE_WEIGHTS: Dict[str, float] = {
    "Phase 4": 1.0,
    "Phase 3": 0.90,
    "Phase 2": 0.70,
    "Phase 2/Phase 3": 0.80,
    "Phase 1/Phase 2": 0.55,
    "Phase 1": 0.45,
    "Early Phase 1": 0.30,
    None: 0.0  # Not a clinical trial
}

# Journal Prestige Tiers (curated list of high-impact journals)
HIGH_PRESTIGE_JOURNALS = {
    # Top tier (score: 95-100)
    "new england journal of medicine": 100,
    "nejm": 100,
    "the lancet": 98,
    "lancet": 98,
    "nature medicine": 97,
    "jama": 96,
    "nature": 95,
    "science": 95,
    "cell": 94,
    "bmj": 93,
    
    # High tier (score: 80-92)
    "annals of internal medicine": 90,
    "lancet oncology": 89,
    "lancet neurology": 88,
    "nature communications": 85,
    "circulation": 87,
    "journal of clinical oncology": 86,
    "blood": 84,
    "gastroenterology": 83,
    "hepatology": 82,
    "diabetes care": 81,
    "european heart journal": 85,
    "plos medicine": 80,
    
    # Mid-high tier (score: 65-79)
    "clinical infectious diseases": 75,
    "clinical cancer research": 74,
    "cancer research": 73,
    "neurology": 72,
    "diabetes": 71,
    "journal of clinical investigation": 78,
    "plos one": 65,
    "frontiers": 66,
    "scientific reports": 67,
}


class ClinicalImpactScorer:
    """
    Calculator for Clinical Impact Score (0-100).
    
    Components:
    1. Study Type Weight (25%)
    2. Recency Score (20%)
    3. Citation Score (20%)
    4. Trial Phase Score (15%)
    5. Journal Prestige Score (10%)
    6. Relevance to User Interest (10%)
    """
    
    # Component weights (must sum to 1.0)
    WEIGHTS = {
        "study_type": 0.25,
        "recency": 0.20,
        "citation": 0.20,
        "trial_phase": 0.15,
        "journal": 0.10,
        "relevance": 0.10
    }
    
    @classmethod
    def calculate_score(
        cls,
        study_type: Optional[str] = None,
        publication_year: Optional[int] = None,
        pub_date: Optional[str] = None,
        citation_count: int = 0,
        trial_phase: Optional[str] = None,
        journal: Optional[str] = None,
        relevance_to_interest: float = 0.5,  # 0.0 to 1.0
        user_keywords: list[str] = None,
        title: Optional[str] = None,
        abstract: Optional[str] = None
    ) -> Dict[str, float]:
        """
        Calculate Clinical Impact Score and component scores.
        
        Returns:
            Dictionary with 'total_score' and individual component scores.
        """
        # 1. Study Type Score (0-100)
        study_type_score = cls._calculate_study_type_score(study_type)
        
        # 2. Recency Score (0-100)
        recency_score = cls._calculate_recency_score(publication_year, pub_date)
        
        # 3. Citation Score (0-100)
        citation_score = cls._calculate_citation_score(citation_count)
        
        # 4. Trial Phase Score (0-100)
        trial_phase_score = cls._calculate_trial_phase_score(trial_phase)
        
        # 5. Journal Prestige Score (0-100)
        journal_score = cls._calculate_journal_score(journal)
        
        # 6. Relevance Score (0-100)
        relevance_score = cls._calculate_relevance_score(
            relevance_to_interest, user_keywords, title, abstract
        )
        
        # Calculate weighted total
        total_score = (
            study_type_score * cls.WEIGHTS["study_type"] +
            recency_score * cls.WEIGHTS["recency"] +
            citation_score * cls.WEIGHTS["citation"] +
            trial_phase_score * cls.WEIGHTS["trial_phase"] +
            journal_score * cls.WEIGHTS["journal"] +
            relevance_score * cls.WEIGHTS["relevance"]
        )
        
        return {
            "clinical_impact_score": round(total_score, 2),
            "study_type_weight": round(study_type_score, 2),
            "recency_score": round(recency_score, 2),
            "citation_score": round(citation_score, 2),
            "trial_phase_score": round(trial_phase_score, 2),
            "journal_prestige_score": round(journal_score, 2),
            "relevance_to_interest": round(relevance_score, 2)
        }
    
    @staticmethod
    def _calculate_study_type_score(study_type: Optional[str]) -> float:
        """Calculate score based on study type (0-100)."""
        if not study_type:
            return 35.0  # Default for unknown
        
        study_type_upper = study_type.upper().replace("-", "_").replace(" ", "_")
        weight = STUDY_TYPE_WEIGHTS.get(study_type_upper, 0.35)
        return weight * 100
    
    @staticmethod
    def _calculate_recency_score(
        publication_year: Optional[int] = None,
        pub_date: Optional[str] = None
    ) -> float:
        """
        Calculate score based on recency (0-100).
        Papers from current year score highest, decaying over time.
        """
        current_year = datetime.now().year
        
        # Try to get year from publication_year or pub_date
        year = publication_year
        if not year and pub_date:
            try:
                year = int(pub_date[:4])
            except (ValueError, TypeError):
                pass
        
        if not year:
            return 50.0  # Default for unknown date
        
        years_old = current_year - year
        
        if years_old <= 0:
            return 100.0  # Current year
        elif years_old == 1:
            return 90.0
        elif years_old == 2:
            return 80.0
        elif years_old <= 5:
            return 70.0 - (years_old - 2) * 5  # 65, 60, 55
        elif years_old <= 10:
            return 50.0 - (years_old - 5) * 3  # 47, 44, 41, 38, 35
        else:
            return max(20.0, 35.0 - (years_old - 10) * 2)  # Decay but floor at 20
    
    @staticmethod
    def _calculate_citation_score(citation_count: int) -> float:
        """
        Calculate score based on citations (0-100).
        Uses logarithmic scale to handle wide range of citations.
        """
        if citation_count <= 0:
            return 20.0  # Base score for uncited papers (may be new)
        
        import math
        
        # Logarithmic scoring with sensible caps
        if citation_count >= 1000:
            return 100.0
        elif citation_count >= 500:
            return 95.0
        elif citation_count >= 200:
            return 90.0
        elif citation_count >= 100:
            return 85.0
        elif citation_count >= 50:
            return 75.0
        elif citation_count >= 20:
            return 65.0
        elif citation_count >= 10:
            return 55.0
        elif citation_count >= 5:
            return 45.0
        else:
            return 25.0 + (citation_count * 4)  # 29, 33, 37, 41
    
    @staticmethod
    def _calculate_trial_phase_score(trial_phase: Optional[str]) -> float:
        """Calculate score based on clinical trial phase (0-100)."""
        if not trial_phase:
            return 0.0  # Not applicable for non-trials
        
        weight = TRIAL_PHASE_WEIGHTS.get(trial_phase, 0.0)
        return weight * 100
    
    @staticmethod
    def _calculate_journal_score(journal: Optional[str]) -> float:
        """Calculate score based on journal prestige (0-100)."""
        if not journal:
            return 50.0  # Default for unknown journal
        
        journal_lower = journal.lower().strip()
        
        # Direct match
        if journal_lower in HIGH_PRESTIGE_JOURNALS:
            return float(HIGH_PRESTIGE_JOURNALS[journal_lower])
        
        # Partial match for variations
        for known_journal, score in HIGH_PRESTIGE_JOURNALS.items():
            if known_journal in journal_lower or journal_lower in known_journal:
                return float(score)
        
        # Check for common journal indicators
        if any(term in journal_lower for term in ["nature", "science", "lancet", "nejm", "jama"]):
            return 85.0
        if any(term in journal_lower for term in ["journal of", "annals of", "archives of"]):
            return 60.0
        if any(term in journal_lower for term in ["international", "european", "american"]):
            return 55.0
        if "preprint" in journal_lower or "arxiv" in journal_lower or "biorxiv" in journal_lower:
            return 45.0  # Preprints are lower but still valuable
        
        return 50.0  # Default middle score
    
    @staticmethod
    def _calculate_relevance_score(
        base_relevance: float = 0.5,
        user_keywords: list[str] = None,
        title: Optional[str] = None,
        abstract: Optional[str] = None
    ) -> float:
        """
        Calculate score based on relevance to user interests (0-100).
        Uses keyword matching and base relevance score.
        """
        relevance = base_relevance * 100
        
        if user_keywords and (title or abstract):
            text = f"{title or ''} {abstract or ''}".lower()
            keywords_lower = [kw.lower() for kw in user_keywords]
            
            # Count keyword matches
            matches = sum(1 for kw in keywords_lower if kw in text)
            match_ratio = matches / len(keywords_lower) if keywords_lower else 0
            
            # Boost relevance based on matches
            keyword_boost = match_ratio * 50  # Up to +50 for perfect match
            relevance = min(100.0, relevance + keyword_boost)
        
        return relevance


def calculate_clinical_impact(
    study_type: Optional[str] = None,
    publication_year: Optional[int] = None,
    pub_date: Optional[str] = None,
    citation_count: int = 0,
    trial_phase: Optional[str] = None,
    journal: Optional[str] = None,
    relevance_to_interest: float = 0.5,
    user_keywords: list[str] = None,
    title: Optional[str] = None,
    abstract: Optional[str] = None
) -> Dict[str, float]:
    """
    Convenience function to calculate Clinical Impact Score.
    
    Returns a dictionary with:
        - clinical_impact_score: Total score (0-100)
        - study_type_weight: Study type component
        - recency_score: Recency component
        - citation_score: Citation component
        - trial_phase_score: Trial phase component
        - journal_prestige_score: Journal prestige component
        - relevance_to_interest: User relevance component
    """
    return ClinicalImpactScorer.calculate_score(
        study_type=study_type,
        publication_year=publication_year,
        pub_date=pub_date,
        citation_count=citation_count,
        trial_phase=trial_phase,
        journal=journal,
        relevance_to_interest=relevance_to_interest,
        user_keywords=user_keywords,
        title=title,
        abstract=abstract
    )
