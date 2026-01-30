"""
Prompt Templates for AI Intelligence Pipeline.
Uses LangChain PromptTemplate for structured LLM interactions.
"""
from langchain_core.prompts import PromptTemplate

# ===========================
# Clinical Relevance Filter Prompt
# ===========================
CLINICAL_FILTER_PROMPT = PromptTemplate(
    input_variables=["title", "abstract", "therapeutic_keywords"],
    template="""You are a clinical research analyst for BioNova AI.
Your task is to determine if a paper is clinically relevant for medical professionals.

THERAPEUTIC FOCUS AREAS: {therapeutic_keywords}

PAPER TITLE: {title}

ABSTRACT: {abstract}

EVALUATION CRITERIA:
1. Does this paper present findings relevant to patient care or clinical practice?
2. Does it involve human subjects, clinical trials, or translational research?
3. Does it relate to the specified therapeutic focus areas?
4. Is it a high-impact study type (RCT, Meta-analysis, Clinical Trial)?

RESPOND WITH JSON ONLY:
{{
    "is_clinically_relevant": true/false,
    "confidence": 0.0 to 1.0,
    "reasoning": "Brief explanation (1 sentence)"
}}
"""
)

# ===========================
# Paper Analysis Prompt
# ===========================
PAPER_ANALYSIS_PROMPT = PromptTemplate(
    input_variables=["title", "abstract", "journal", "pub_date"],
    template="""You are a senior biomedical research analyst for BioNova AI.
Analyze this paper and provide structured clinical intelligence.

TITLE: {title}
JOURNAL: {journal}
PUBLICATION DATE: {pub_date}
ABSTRACT: {abstract}

REQUIRED ANALYSIS:

1. CLINICAL SUMMARY: Provide exactly 4 sentences covering:
   - Sentence 1: Study purpose/objective
   - Sentence 2: Methodology/approach
   - Sentence 3: Key findings/results
   - Sentence 4: Clinical implications

2. STUDY TYPE: Classify as one of:
   - CLINICAL_TRIAL
   - RCT (Randomized Controlled Trial)
   - META_ANALYSIS
   - SYSTEMATIC_REVIEW
   - OBSERVATIONAL
   - CASE_STUDY
   - PRECLINICAL
   - COMMENTARY
   - REVIEW
   - OTHER

3. KEY OUTCOME: Single most important finding (1-2 sentences)

4. CONFIDENCE SCORE: Your confidence in this analysis (0.0 to 1.0)

RESPOND WITH JSON ONLY:
{{
    "clinical_summary": "4-sentence summary",
    "study_type": "STUDY_TYPE_ENUM",
    "key_outcome": "Primary finding",
    "confidence_score": 0.0 to 1.0
}}
"""
)

# ===========================
# Batch Meta-Insight Prompt
# ===========================
META_INSIGHT_PROMPT = PromptTemplate(
    input_variables=["paper_summaries", "therapeutic_areas", "total_count"],
    template="""You are BioNova AI's intelligence synthesis engine.
Generate a strategic overview of the current research landscape.

THERAPEUTIC FOCUS: {therapeutic_areas}
TOTAL PAPERS ANALYZED: {total_count}

TOP PAPER SUMMARIES:
{paper_summaries}

GENERATE A META-INSIGHT (2-3 sentences) that:
1. Identifies emerging trends or patterns
2. Highlights the most impactful findings
3. Provides actionable intelligence for clinical stakeholders

Respond with the insight text only. No JSON.
"""
)

# ===========================
# Journal Prestige Assessment
# ===========================
JOURNAL_PRESTIGE_PROMPT = PromptTemplate(
    input_variables=["journal_name"],
    template="""Rate the prestige of this biomedical journal on a scale of 0-100.

JOURNAL: {journal_name}

Consider:
- Impact factor tier (top-tier journals like NEJM, Lancet, Nature Medicine = 90-100)
- Specialty journals with high impact = 70-89
- Standard peer-reviewed journals = 50-69
- Lower-tier or regional journals = 30-49
- Unknown or predatory journals = 0-29

RESPOND WITH JSON ONLY:
{{
    "prestige_score": 0-100,
    "tier": "top/high/standard/low/unknown"
}}
"""
)

# ===========================
# Quick Relevance Check (for high-throughput filtering)
# ===========================
QUICK_RELEVANCE_PROMPT = PromptTemplate(
    input_variables=["title", "keywords"],
    template="""Is this paper title relevant to the keywords?

TITLE: {title}
KEYWORDS: {keywords}

Respond with JSON: {{"relevant": true/false, "score": 0.0-1.0}}
"""
)
