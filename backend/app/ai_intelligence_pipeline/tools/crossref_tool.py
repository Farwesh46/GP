"""
CrossRef API Tool for LangChain
Fetches papers with DOI resolution and citation data from CrossRef.
"""
from typing import Type, Optional
from datetime import datetime, timedelta
import httpx
from pydantic import BaseModel, Field
from langchain_core.tools import BaseTool
from langchain_core.callbacks import CallbackManagerForToolRun

from .base import PaperResult, ToolSearchInput


class CrossRefSearchInput(ToolSearchInput):
    """Extended input for CrossRef-specific options."""
    filter_types: list[str] = Field(
        default_factory=lambda: ["journal-article"],
        description="Content types: journal-article, proceedings-article, book-chapter, etc."
    )


class CrossRefTool(BaseTool):
    """
    LangChain tool for searching CrossRef.
    Provides access to DOI metadata and citation information.
    """
    name: str = "crossref_search"
    description: str = """Search CrossRef for academic publications via DOI metadata.
    Returns papers with publisher info, funding data, and reference counts.
    Best for: DOI resolution, publisher metadata, comprehensive bibliography.
    """
    args_schema: Type[BaseModel] = CrossRefSearchInput
    
    base_url: str = "https://api.crossref.org"
    
    def _run(
        self,
        keywords: list[str],
        max_results: int = 10,
        days_back: int = 30,
        filter_types: list[str] = None,
        run_manager: Optional[CallbackManagerForToolRun] = None
    ) -> dict:
        """Synchronous run."""
        import asyncio
        return asyncio.run(self._arun(keywords, max_results, days_back, filter_types))
    
    async def _arun(
        self,
        keywords: list[str],
        max_results: int = 10,
        days_back: int = 30,
        filter_types: list[str] = None,
        run_manager: Optional[CallbackManagerForToolRun] = None
    ) -> dict:
        """Async search of CrossRef."""
        try:
            # Build query
            query = " ".join(keywords)
            
            # Date filter
            from_date = (datetime.now() - timedelta(days=days_back)).strftime("%Y-%m-%d")
            
            async with httpx.AsyncClient(timeout=30.0, trust_env=False) as client:
                params = {
                    "query": query,
                    "rows": max_results,
                    "sort": "relevance",
                    "order": "desc",
                    "filter": f"from-pub-date:{from_date}",
                    "select": "DOI,title,abstract,author,container-title,published,is-referenced-by-count,type,URL"
                }
                
                # Add content type filter
                if filter_types:
                    type_filter = ",".join([f"type:{t}" for t in filter_types])
                    params["filter"] = f"{params['filter']},{type_filter}"
                
                headers = {
                    "User-Agent": "BioNovaAI/1.0 (mailto:bionova-ai@agilisium.com)"
                }
                
                response = await client.get(
                    f"{self.base_url}/works",
                    params=params,
                    headers=headers
                )
                response.raise_for_status()
                data = response.json()
                
                papers = self._parse_response(data)
                
                return {
                    "success": True,
                    "source": "crossref",
                    "count": len(papers),
                    "papers": [p.model_dump() for p in papers]
                }
                
        except Exception as e:
            return {
                "success": False,
                "source": "crossref",
                "error": str(e),
                "papers": []
            }
    
    def _parse_response(self, data: dict) -> list[PaperResult]:
        """Parse CrossRef JSON response."""
        papers = []
        
        message = data.get("message", {})
        items = message.get("items", [])
        
        for item in items:
            # DOI
            doi = item.get("DOI")
            
            # Title
            titles = item.get("title", [])
            title = titles[0] if titles else "No title"
            
            # Abstract
            abstract = item.get("abstract")
            # Clean HTML from abstract
            if abstract:
                import re
                abstract = re.sub(r'<[^>]+>', '', abstract)
            
            # Authors
            authors = []
            author_list = item.get("author", [])
            for author in author_list[:10]:
                given = author.get("given", "")
                family = author.get("family", "")
                name = f"{given} {family}".strip()
                if name:
                    authors.append(name)
            
            # Journal
            container = item.get("container-title", [])
            journal = container[0] if container else None
            
            # Publication date
            pub_date = None
            pub_year = None
            published = item.get("published", {})
            date_parts = published.get("date-parts", [[]])
            if date_parts and date_parts[0]:
                parts = date_parts[0]
                if len(parts) >= 1:
                    pub_year = parts[0]
                    pub_date = str(pub_year)
                    if len(parts) >= 2:
                        pub_date += f"-{parts[1]:02d}"
                        if len(parts) >= 3:
                            pub_date += f"-{parts[2]:02d}"
            
            # Citation count
            citation_count = item.get("is-referenced-by-count", 0)
            
            # Source URL
            source_url = item.get("URL") or f"https://doi.org/{doi}" if doi else None
            
            papers.append(PaperResult(
                doi=doi,
                title=title,
                abstract=abstract,
                authors=authors,
                journal=journal,
                pub_date=pub_date,
                publication_year=pub_year,
                source="crossref",
                source_url=source_url,
                citation_count=citation_count
            ))
        
        return papers
