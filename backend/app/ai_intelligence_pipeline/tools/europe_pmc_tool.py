"""
Europe PMC API Tool for LangChain
Fetches papers from Europe PubMed Central database.
"""
from typing import Type, Optional
from datetime import datetime, timedelta
import httpx
from pydantic import BaseModel, Field
from langchain_core.tools import BaseTool
from langchain_core.callbacks import CallbackManagerForToolRun

from .base import PaperResult, ToolSearchInput


class EuropePMCTool(BaseTool):
    """
    LangChain tool for searching Europe PMC.
    Europe PMC provides access to worldwide life sciences literature.
    """
    name: str = "europe_pmc_search"
    description: str = """Search Europe PMC for biomedical and life sciences literature.
    Returns papers with full-text availability indicators, citations, and European research focus.
    Best for: Open access papers, European research, life sciences literature.
    """
    args_schema: Type[BaseModel] = ToolSearchInput
    
    base_url: str = "https://www.ebi.ac.uk/europepmc/webservices/rest"
    
    def _run(
        self,
        keywords: list[str],
        max_results: int = 10,
        days_back: int = 30,
        run_manager: Optional[CallbackManagerForToolRun] = None
    ) -> dict:
        """Synchronous run."""
        import asyncio
        return asyncio.run(self._arun(keywords, max_results, days_back))
    
    async def _arun(
        self,
        keywords: list[str],
        max_results: int = 10,
        days_back: int = 30,
        run_manager: Optional[CallbackManagerForToolRun] = None
    ) -> dict:
        """Async search of Europe PMC."""
        try:
            # Build search query - Use AND for precision
            query = " AND ".join([f'"{kw}"' for kw in keywords])
            
            # Add date filter
            min_date = (datetime.now() - timedelta(days=days_back)).strftime("%Y-%m-%d")
            query += f" AND (FIRST_PDATE:[{min_date} TO *])"
            
            async with httpx.AsyncClient(timeout=30.0, trust_env=False) as client:
                params = {
                    "query": query,
                    "format": "json",
                    "pageSize": max_results,
                    "sort": "CITED desc",  # Sort by citations
                    "resultType": "core"  # Get full results
                }
                
                response = await client.get(
                    f"{self.base_url}/search",
                    params=params
                )
                response.raise_for_status()
                data = response.json()
                
                papers = self._parse_response(data)
                
                return {
                    "success": True,
                    "source": "europe_pmc",
                    "count": len(papers),
                    "papers": [p.model_dump() for p in papers]
                }
                
        except Exception as e:
            return {
                "success": False,
                "source": "europe_pmc",
                "error": str(e),
                "papers": []
            }
    
    def _parse_response(self, data: dict) -> list[PaperResult]:
        """Parse Europe PMC JSON response."""
        papers = []
        
        result_list = data.get("resultList", {}).get("result", [])
        
        for item in result_list:
            # Extract identifiers
            pmid = item.get("pmid")
            pmc_id = item.get("pmcid")
            doi = item.get("doi")
            
            # Basic metadata
            title = item.get("title", "No title")
            abstract = item.get("abstractText")
            journal = item.get("journalTitle")
            
            # Authors
            authors = []
            author_list = item.get("authorList", {}).get("author", [])
            for author in author_list[:10]:
                full_name = author.get("fullName")
                if full_name:
                    authors.append(full_name)
            
            # Publication date
            pub_date = item.get("firstPublicationDate")
            pub_year = None
            if pub_date:
                try:
                    pub_year = int(pub_date.split("-")[0])
                except (ValueError, IndexError):
                    pass
            
            # Citations
            citation_count = item.get("citedByCount", 0)
            
            # Source URL
            source_url = None
            if pmc_id:
                source_url = f"https://europepmc.org/article/PMC/{pmc_id}"
            elif pmid:
                source_url = f"https://europepmc.org/article/MED/{pmid}"
            
            papers.append(PaperResult(
                pmid=pmid,
                pmc_id=pmc_id,
                doi=doi,
                title=title,
                abstract=abstract,
                authors=authors,
                journal=journal,
                pub_date=pub_date,
                publication_year=pub_year,
                source="europe_pmc",
                source_url=source_url,
                citation_count=citation_count
            ))
        
        return papers
