"""
Springer Nature Tool for LangChain
Fetches papers from Springer Nature API.
"""
import os
from typing import Type, Optional
from datetime import datetime, timedelta
import httpx
from pydantic import BaseModel
from langchain_core.tools import BaseTool
from langchain_core.callbacks import CallbackManagerForToolRun

from .base import PaperResult, ToolSearchInput


class SpringerNatureTool(BaseTool):
    """
    LangChain tool for searching Springer Nature.
    Accesses over 13 million documents from Springer, Nature, and other journals.
    """
    name: str = "springer_nature_search"
    description: str = """Search Springer Nature for high-quality scientific papers.
    Includes content from Springer, Nature, BioMed Central, and Palgrave Macmillan.
    Best for: Authoritative peer-reviewed research, Nature journals.
    """
    args_schema: Type[BaseModel] = ToolSearchInput
    
    base_url: str = "http://api.springernature.com/meta/v2/json"
    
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
        """Async search of Springer Nature."""
        print(f"Calling tool: {self.name}")  # Verify invocation
        
        api_key = os.getenv("SPRINGER_API_KEY")
        if not api_key:
            return {
                "success": False,
                "source": "springer_nature",
                "error": "Missing SPRINGER_API_KEY environment variable",
                "papers": []
            }
        
        try:
            # Build query
            # q=(keyword1 OR keyword2)
            query_str = " OR ".join(keywords)
            q_param = f"({query_str})"
            
            # Add date filter? Springer API supports recent?
            # q=keyword AND date:2023-01-01
            # But date syntax is specific.
            # Using 'datefrom' parameter seems not standard in V2 Meta, usually part of 'q'.
            # q=keyword datefrom:2023-01-01
            
            # Note: Springer API date format in q is `date:yyyy-mm-dd` or ranges?
            # Let's try to just sort by date if possible, or filter post-fetch if query is complex.
            # But query param `s=1&p=10` is for paging.
            # `sort=date`?
            
            # Let's just search and sort? Springer API docs say 's' is start, 'p' is page size.
            # Sorting might not be explicit?
            # We'll use 'q' with keyword.
            
            async with httpx.AsyncClient(timeout=30.0, trust_env=False) as client:
                params = {
                    "q": q_param,
                    "api_key": api_key,
                    "p": max_results,
                    "s": 1
                }
                
                response = await client.get(self.base_url, params=params)
                if response.status_code == 401 or response.status_code == 403:
                     return {
                        "success": False,
                        "source": "springer_nature",
                        "error": "Invalid API Key",
                        "papers": []
                    }
                
                response.raise_for_status()
                data = response.json()
                
                papers = self._parse_response(data)
                
                return {
                    "success": True,
                    "source": "springer_nature",
                    "count": len(papers),
                    "papers": [p.model_dump() for p in papers]
                }
                
        except Exception as e:
            return {
                "success": False,
                "source": "springer_nature",
                "error": str(e),
                "papers": []
            }
    
    def _parse_response(self, data: dict) -> list[PaperResult]:
        """Parse Springer JSON response."""
        papers = []
        
        records = data.get("records", [])
        
        for item in records:
            # Metadata
            title = item.get("title", "No title")
            abstract = item.get("abstract", "")
            journal = item.get("publicationName")
            doi = item.get("doi")
            pub_date = item.get("publicationDate")
            
            # URLs
            source_url = None
            urls = item.get("url", [])
            if urls:
                # Provide the first URL (usually abstract or html)
                source_url = urls[0].get("value")
            
            # Authors
            authors = []
            creators = item.get("creators", [])
            for c in creators:
                creator_name = c.get("creator")
                if creator_name:
                    authors.append(creator_name)
            
            # Year
            pub_year = None
            if pub_date:
                try:
                    pub_year = int(pub_date.split("-")[0])
                except (ValueError, IndexError):
                    pass
            
            papers.append(PaperResult(
                doi=doi,
                title=title,
                abstract=abstract,
                authors=authors,
                journal=journal,
                pub_date=pub_date,
                publication_year=pub_year,
                source="springer_nature",
                source_url=source_url or f"https://doi.org/{doi}" if doi else None,
                citation_count=0  # Not provided by Springer basic meta API
            ))
        
        return papers
