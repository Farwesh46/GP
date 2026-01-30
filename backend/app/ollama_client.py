"""
Ollama client for unified analysis using llama3.1:8b-instruct.
"""
from __future__ import annotations
import httpx
import json
from typing import Dict, Any, Optional
from app.config import get_settings

settings = get_settings()

async def analyze_paper_with_llama(title: str, abstract: str) -> Dict[str, Any]:
    """
    Performs unified analysis (relevance, summary, insight) in ONE call to Llama 3.1.
    """
    prompt = f"""
You are a senior biomedical research analyst for BioNova AI.
Analyze the following paper and provide scientific metadata.

TITLE: {title}
ABSTRACT: {abstract[:3000]}

TASKS:
1. Classify the paper's relevance to clinical medicine and biomedical advancement.
2. Provide a relevance rating (High, Medium, or Low).
3. Assign a confidence score in your assessment (0.0 to 1.0).
4. Calculate a matching rate percentage based on mainstream therapeutic impact (0-100).
5. Generate a concise scientific summary (2-3 sentences).
6. Detail why this paper matters.
7. Explain the clinical significance.
8. Assess the research impact.

OUTPUT REQUIREMENT:
You MUST respond with valid JSON ONLY. No other text.

JSON FORMAT:
{{
  "relevant": boolean,
  "relevance_rating": "High/Medium/Low",
  "confidence_score": float,
  "matching_rate": float,
  "summary": "concise scientific summary",
  "why_it_matters": "explanation of why it matters",
  "clinical_significance": "details on clinical impact",
  "research_impact": "details on research influence"
}}
"""
    
    payload = {
        "model": settings.OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0.1,
            "num_predict": 1024
        }
    }

    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(settings.OLLAMA_TIMEOUT), trust_env=False) as client:
            response = await client.post(f"{settings.OLLAMA_BASE_URL}/api/generate", json=payload)
            response.raise_for_status()
            
            result_text = response.json().get("response", "{}")
            return json.loads(result_text)
    except Exception as e:
        print(f"Ollama Llama 3.1 analysis error: {e}")
        return {
            "relevant": False,
            "relevance_rating": "Low",
            "confidence_score": 0.0,
            "matching_rate": 0.0,
            "summary": "Error during AI generation.",
            "why_it_matters": "Generation failed.",
            "clinical_significance": "N/A",
            "research_impact": "N/A"
        }
