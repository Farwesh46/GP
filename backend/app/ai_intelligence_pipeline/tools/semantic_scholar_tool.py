"""
Semantic Scholar API Tool for LangChain
Fetches papers with citation data from Semantic Scholar.
"""
from typing import Type, Optional
from datetime import datetime, timedelta
import httpx
from pydantic import BaseModel, Field
from langchain_core.tools import BaseTool
from langchain_core.callbacks import CallbackManagerForToolRun

from .base import PaperResult, ToolSearchInput


class SemanticScholarSearchInput(ToolSearchInput):
    """Extended input for Semantic Scholar-specific options."""
    fields_of_study: list[str] = Field(
        default_factory=lambda: ["Medicine", "Biology"],
        description="Fields to filter: Medicine, Biology, Chemistry, etc."
    )
    min_citation_count: int = Field(
        default=0,
        description="Minimum citation count filter"
    )


class SemanticScholarTool(BaseTool):
    """
    LangChain tool for searching Semantic Scholar.
    Provides access to papers with rich citation and influence metrics.
    """
    name: str = "semantic_scholar_search"
    description: str = """Search Semantic Scholar for academic papers with citation analysis.
    Returns papers with citation counts, influential citations, and paper embeddings.
    Best for: Citation impact analysis, highly-cited papers, cross-disciplinary research.
    """
    args_schema: Type[BaseModel] = SemanticScholarSearchInput
    
    base_url: str = "https://api.semanticscholar.org/graph/v1"
    
    def _run(
        self,
        keywords: list[str],
        max_results: int = 10,
        days_back: int = 30,
        fields_of_study: list[str] = None,
        min_citation_count: int = 0,
        run_manager: Optional[CallbackManagerForToolRun] = None
    ) -> dict:
        """Synchronous run."""
        import asyncio
        return asyncio.run(self._arun(keywords, max_results, days_back, fields_of_study, min_citation_count))
    
    async def _arun(
        self,
        keywords: list[str],
        max_results: int = 10,
        days_back: int = 30,
        fields_of_study: list[str] = None,
        min_citation_count: int = 0,
        run_manager: Optional[CallbackManagerForToolRun] = None
    ) -> dict:
        """Async search of Semantic Scholar."""
        try:
            # Build query
            query = " ".join(keywords)
            
            # Calculate year filter
            min_year = datetime.now().year if days_back <= 365 else datetime.now().year - 1
            if days_back > 365:
                min_year = datetime.now().year - (days_back // 365)
            
            async with httpx.AsyncClient(timeout=30.0, trust_env=False) as client:
                params = {
                    "query": query,
                    "limit": max_results,
                    "fields": "paperId,externalIds,title,abstract,authors,venue,year,citationCount,influentialCitationCount,publicationDate,openAccessPdf",
                    "year": f"{min_year}-"  # Papers from min_year onwards
                }
                
                # Add fields of study filter
                if fields_of_study:
                    params["fieldsOfStudy"] = ",".join(fields_of_study)
                
                headers = {
                    "Accept": "application/json",
                    "User-Agent": "BioNovaAI/1.0"
                }

                try:
                    response = await client.get(
                        f"{self.base_url}/paper/search",
                        params=params,
                        headers=headers
                    )
                    
                    if response.status_code == 429:
                        return {
                            "success": False, 
                            "papers": [], 
                            "count": 0, 
                            "error": "Semantic Scholar Rate Limit Exceeded"
                        }
                    
                    response.raise_for_status()
                except httpx.HTTPStatusError as e:
                    return {"success": False, "papers": [], "count": 0, "error": f"HTTP Error: {str(e)}"}
                
                data = response.json()
                
                papers = self._parse_response(data, min_citation_count)
                
                return {
                    "success": True,
                    "source": "semantic_scholar",
                    "count": len(papers),
                    "papers": [p.model_dump() for p in papers]
                }
                
        except Exception as e:
            return {
                "success": False,
                "source": "semantic_scholar",
                "error": str(e),
                "papers": []
            }
    
    def _parse_response(self, data: dict, min_citation_count: int = 0) -> list[PaperResult]:
        """Parse Semantic Scholar JSON response."""
        papers = []
        
        items = data.get("data", [])
        
        for item in items:
            # Filter by citation count
            citation_count = item.get("citationCount", 0) or 0
            if citation_count < min_citation_count:
                continue
            
            # IDs
            semantic_id = item.get("paperId")
            external_ids = item.get("externalIds", {}) or {}
            pmid = external_ids.get("PubMed")
            doi = external_ids.get("DOI")
            pmc_id = external_ids.get("PubMedCentral")
            
            # Basic info
            title = item.get("title", "No title")
            abstract = item.get("abstract")
            journal = item.get("venue")
            
            # Authors
            authors = []
            author_list = item.get("authors", []) or []
            for author in author_list[:10]:
                name = author.get("name")
                if name:
                    authors.append(name)
            
            # Date
            pub_date = item.get("publicationDate")
            pub_year = item.get("year")
            
            # Source URL
            source_url = f"https://www.semanticscholar.org/paper/{semantic_id}" if semantic_id else None
            
            # Check for open access PDF
            oa_pdf = item.get("openAccessPdf")
            if oa_pdf and isinstance(oa_pdf, dict):
                pdf_url = oa_pdf.get("url")
                if pdf_url:
                    source_url = pdf_url
            
            papers.append(PaperResult(
                source_id=semantic_id,
                pmid=pmid,
                doi=doi,
                pmc_id=pmc_id,
                title=title,
                abstract=abstract,
                authors=authors,
                journal=journal,
                pub_date=pub_date,
                publication_year=pub_year,
                source="semantic_scholar",
                source_url=source_url,
                citation_count=citation_count
            ))
        
        return papers
