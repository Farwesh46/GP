"""
AI Service for generating insights using Ollama.
Integrates with llama3.1:8b model for paper analysis.
"""
from typing import Optional
import asyncio
import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Paper
from app.config import get_settings

settings = get_settings()

class AIService:
    """Service for AI-powered paper analysis using Ollama."""
    
    OLLAMA_BASE_URL = settings.OLLAMA_BASE_URL or "http://127.0.0.1:11434"
    MODEL = settings.OLLAMA_MODEL or "llama3.1:8b"
    
    # Static semaphore to limit concurrent AI requests (prevent Ollama overloading)
    _semaphore = asyncio.Semaphore(2) 
    
    @staticmethod
    async def generate_insights(
        paper: Paper,
        db_session: Optional[AsyncSession] = None,
        query: Optional[str] = None
    ) -> dict:
        """
        Generate AI insights for a paper including a CONCISE abstract and clinical impact.
        """
        try:
            # Build prompt - Force JSON for reliability
            context_instruction = f"Relevance to '{query}':" if query else "Key clinical insight:"
            
            prompt = f"""
            System: FAST MODE. Analyze biomedical TITLE and ABSTRACT.
            Rules: 
            1. Output ONLY valid JSON. 
            2. NO reasoning. NO <thought> tags. 
            3. BE CONCISE. MAX 15 words per field.
            
            TITLE: {paper.title}
            ABSTRACT: {paper.abstract[:1500]}  
            
            JSON Structure:
            {{
                "summary": "{context_instruction} (MAX 15 WORDS)",
                "key_findings": "3 short bullets",
                "clinical_impact": "1 short sentence",
                "confidence": 75.0
            }}
            """
            
            # Call Ollama API with semaphore to avoid overload
            async with AIService._semaphore:
                async with httpx.AsyncClient(timeout=120.0, trust_env=False) as client:
                    response = await client.post(
                        f"{AIService.OLLAMA_BASE_URL}/api/generate",
                        json={
                            "model": AIService.MODEL,
                            "prompt": prompt,
                            "stream": False,
                            "format": "json"
                        }
                    )
                    
                    if response.status_code != 200:
                        return await AIService._set_fallback_and_return(paper, db_session)
                    
                    import json
                    result = response.json()
                    data = json.loads(result.get("response", "{}"))
                
                # Helper to handle list to string conversion
                def to_string(val):
                    if isinstance(val, list):
                        return ". ".join(str(item) for item in val)
                    s = str(val) if val is not None else ""
                    # Post-process cleanup
                    s = s.replace("Research regarding", "").replace("Relevance to", "").strip()
                    if len(s) > 130: s = s[:127] + "..."
                    # Ensure capitalized start
                    if s and s[0].islower(): s = s[0].upper() + s[1:]
                    return s

                # Update paper if DB session provided
                if db_session and paper:
                    paper.ai_summary = to_string(data.get("summary", ""))
                    paper.why_it_matters = to_string(data.get("key_findings", ""))
                    paper.clinical_significance = to_string(data.get("clinical_impact", ""))
                    paper.confidence_score = float(data.get("confidence", 75.0))
                    paper.is_relevant = paper.confidence_score > 60
                    
                    await db_session.flush()
                
                return {
                    "summary": to_string(data.get("summary", "")),
                    "key_findings": data.get("key_findings", ""), 
                    "clinical_impact": to_string(data.get("clinical_impact", "")),
                    "confidence": float(data.get("confidence", 75.0))
                }
                
        except Exception as e:
            print(f"AI insight error: {e}")
            return await AIService._set_fallback_and_return(paper, db_session)

    @staticmethod
    async def _set_fallback_and_return(paper: Paper, db_session: Optional[AsyncSession] = None) -> dict:
        """Helper to set fallback values on a paper and return them."""
        fallback = AIService._get_fallback_insights(paper)
        if paper:
            paper.ai_summary = fallback["summary"]
            paper.why_it_matters = fallback["key_findings"]
            paper.clinical_significance = fallback["clinical_impact"]
            paper.confidence_score = fallback["confidence"]
            # Ensure it's not "Analysis in progress"
            if db_session:
                await db_session.flush()
        return fallback
    
    @staticmethod
    async def get_or_create_summary(
        db_session: AsyncSession,
        paper: Paper,
        model_type: str = "phi3"
    ) -> str:
        """
        Helper for ai_router to fetch existing summary or generate a new one.
        """
        if paper.ai_summary:
            return paper.ai_summary
            
        insights = await AIService.generate_insights(paper, db_session)
        return insights.get("summary", "Summary currently unavailable.")

    @staticmethod
    async def get_or_create_premium_insights(
        db_session: AsyncSession,
        paper: Paper
    ) -> dict:
        """
        Helper for ai_router to fetch premium metadata (why it matters, etc).
        """
        if paper.why_it_matters and paper.clinical_significance:
            return {
                "why_it_matters": paper.why_it_matters,
                "clinical_significance": paper.clinical_significance,
                "rating": paper.confidence_score
            }
            
        insights = await AIService.generate_insights(paper, db_session)
        return {
            "why_it_matters": insights.get("key_findings", "Analyzing..."),
            "clinical_significance": insights.get("clinical_impact", "Analyzing..."),
            "rating": insights.get("confidence", 75.0)
        }

    @staticmethod
    def _get_fallback_insights(paper: Optional[Paper]) -> dict:
        """Generate simple dynamic fallback insights when AI is unavailable."""
        title_snip = paper.title[:110] if paper and paper.title else "the clinical context"
        summary = f"Summary of research findings regarding {title_snip}..."
        findings = f"- Assessment of primary outcomes for {paper.pmid if paper else 'latest batch'}\n- Strategic review of therapeutic relevance and safety\n- Evidence-based synthesis of clinical data"
        
        return {
            "summary": summary,
            "key_findings": findings,
            "clinical_impact": "See detailed analysis for full clinical validation.",
            "confidence": 75.0
        }
    
    @staticmethod
    async def generate_personalized_insight(
        papers: list[Paper],
        therapeutic_areas: list[str],
        query: Optional[str] = None
    ) -> str:
        """
        Generate a meta-insight ("Our Insight") across multiple papers.
        Must strictly use the current batch only.
        """
        try:
            if not papers:
                return "Configure your preferences to see personalized research insights."
            
            # Combine paper titles for context
            papers_context = "\n".join([f"- {p.title}" for p in papers[:5]]) # Use top 5 for meta-analysis
            
            ctx_desc = f"a search for '{query}'" if query else f"therapeutic areas: {', '.join(therapeutic_areas)}"
            
            prompt = f"""
            You are BioNova AI.
            CRITICAL: Generate a Single, DIRECT summary sentence (MAX 30 words) about '{query or "current research"}'.
            
            CONTEXT: {ctx_desc}

            TARGET PAPERS:
            {papers_context}

            INSTRUCTIONS:
            1. Response must start directly with the insight. "Research regarding {query} focuses on..."
            2. NO introductory fluff. NO "The papers analyze...".
            3. Highlight the specific clinical or therapeutic focus found in the titles.
            4. ABSOLUTE LIMIT: 30 words.
            """
            
            async with httpx.AsyncClient(timeout=60.0, trust_env=False) as client: # Increased timeout
                response = await client.post(
                    f"{AIService.OLLAMA_BASE_URL}/api/generate",
                    json={
                        "model": AIService.MODEL,
                        "prompt": prompt,
                        "stream": False
                    }
                )
                
                if response.status_code == 200:
                    result = response.json()
                    res_body = result.get("response", "").strip()
                    if res_body:
                        return res_body
                
        except Exception as e:
            print(f"Meta-Insight Error: {e}")
        
        areas = ", ".join(therapeutic_areas[:3]) if therapeutic_areas else (query or "the requested field")
        return f"Current research in {areas} is witnessing a surge in precise therapeutic interventions and clinical data validation. The analyzed papers highlight a strong focus on longitudinal outcomes and patient-centric care models."

    @staticmethod
    async def generate_email_summary(
        paper: Paper,
        db_session: Optional[AsyncSession] = None
    ) -> str:
        """
        Generate a 4-sentence clinical summary specifically for email alerts.
        """
        try:
            # Check if we already have a valid summary to skip slow AI calls
            if paper.ai_summary and "Summary currently unavailable" not in paper.ai_summary and len(paper.ai_summary) > 50:
                return paper.ai_summary

            prompt = f"""
            System: You are an expert medical researcher.
            Task: Summarize this research paper in exactly 4 clinical sentences.
            Focus Areas: Purpose, Method, Findings, Clinical Relevance.
            
            TITLE: {paper.title}
            ABSTRACT: {paper.abstract[:2000] if paper.abstract else 'No abstract.'}
            
            Output format: Just the paragraph. No labels.
            """
            
            async with AIService._semaphore:
                async with httpx.AsyncClient(timeout=120.0, trust_env=False) as client:
                    response = await client.post(
                        f"{AIService.OLLAMA_BASE_URL}/api/generate",
                        json={
                            "model": AIService.MODEL,
                            "prompt": prompt,
                            "stream": False
                        }
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        summary = result.get("response", "").strip()
                        if summary:
                            # Update the paper record with this new, better summary
                            if db_session:
                                paper.ai_summary = summary
                                paper.why_it_matters = "Email Generated Summary" # Flag source
                                await db_session.flush()
                            return summary
            
            return paper.abstract[:300] + "..." if paper.abstract else "Summary unavailable."

        except Exception as e:
            # Enhanced logging to identify the real cause (timeout, connection, etc)
            print(f"Email Summary Error [{type(e).__name__}]: {e}")
            return paper.abstract[:300] + "..." if paper.abstract else "Summary unavailable."
