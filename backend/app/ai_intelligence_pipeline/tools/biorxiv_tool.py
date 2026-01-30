"""
bioRxiv / medRxiv API Tool for LangChain
Fetches preprints from bioRxiv and medRxiv servers.
"""
from typing import Type, Optional, Literal
from datetime import datetime, timedelta
import httpx
from pydantic import BaseModel, Field
from langchain_core.tools import BaseTool
from langchain_core.callbacks import CallbackManagerForToolRun

from .base import PaperResult, ToolSearchInput


class BioRxivSearchInput(ToolSearchInput):
    """Extended input for bioRxiv/medRxiv-specific options."""
    server: Literal["biorxiv", "medrxiv", "both"] = Field(
        default="both",
        description="Which preprint server to search: biorxiv, medrxiv, or both"
    )


class BioRxivTool(BaseTool):
    """
    LangChain tool for searching bioRxiv and medRxiv preprint servers.
    Provides access to latest preprints before peer review.
    """
    name: str = "biorxiv_medrxiv_search"
    description: str = """Search bioRxiv and medRxiv for preprints.
    Returns cutting-edge research before peer review publication.
    Best for: Latest findings, emerging research, preprint discovery.
    """
    args_schema: Type[BaseModel] = BioRxivSearchInput
    
    # bioRxiv/medRxiv API base URLs
    base_url: str = "https://api.biorxiv.org"
    
    def _run(
        self,
        keywords: list[str],
        max_results: int = 10,
        days_back: int = 30,
        server: str = "both",
        run_manager: Optional[CallbackManagerForToolRun] = None
    ) -> dict:
        """Synchronous run."""
        import asyncio
        return asyncio.run(self._arun(keywords, max_results, days_back, server))
    
    async def _arun(
        self,
        keywords: list[str],
        max_results: int = 10,
        days_back: int = 30,
        server: str = "both",
        run_manager: Optional[CallbackManagerForToolRun] = None
    ) -> dict:
        """Async search of bioRxiv/medRxiv."""
        try:
            all_papers = []
            
            # Date range
            end_date = datetime.now().strftime("%Y-%m-%d")
            start_date = (datetime.now() - timedelta(days=days_back)).strftime("%Y-%m-%d")
            
            # Determine which servers to query
            servers_to_query = []
            if server in ["biorxiv", "both"]:
                servers_to_query.append("biorxiv")
            if server in ["medrxiv", "both"]:
                servers_to_query.append("medrxiv")
            
            async with httpx.AsyncClient(timeout=30.0, verify=False, trust_env=False) as client:
                for srv in servers_to_query:
                    try:
                        # bioRxiv/medRxiv API uses a content endpoint
                        # We need to fetch recent papers and filter by keywords
                        response = await client.get(
                            f"{self.base_url}/details/{srv}/{start_date}/{end_date}/0/{max_results}",
                            headers={"Accept": "application/json"}
                        )
                        response.raise_for_status()
                        data = response.json()
                        
                        papers = self._parse_response(data, srv, keywords)
                        all_papers.extend(papers)
                        
                    except Exception as e:
                        print(f"Error fetching from {srv}: {e}")
                        continue
            
            # Sort by date and limit results
            all_papers.sort(key=lambda x: x.pub_date or "", reverse=True)
            all_papers = all_papers[:max_results]
            
            return {
                "success": True,
                "source": "biorxiv_medrxiv",
                "count": len(all_papers),
                "papers": [p.model_dump() for p in all_papers]
            }
            
        except Exception as e:
            return {
                "success": False,
                "source": "biorxiv_medrxiv",
                "error": str(e),
                "papers": []
            }
    
    def _parse_response(self, data: dict, server: str, keywords: list[str]) -> list[PaperResult]:
        """Parse bioRxiv/medRxiv JSON response with keyword filtering."""
        papers = []
        
        collection = data.get("collection", [])
        
        # Convert keywords to lowercase for matching
        keywords_lower = [kw.lower() for kw in keywords]
        
        for item in collection:
            # Basic info
            title = item.get("title", "No title")
            abstract = item.get("abstract", "")
            
            # Keyword filtering - check if any keyword appears in title or abstract
            text_to_search = f"{title} {abstract}".lower()
            if keywords_lower:
                if not any(kw in text_to_search for kw in keywords_lower):
                    continue  # Skip papers that don't match keywords
            
            # DOI
            doi = item.get("doi")
            
            # Authors (comes as semicolon-separated string)
            authors_str = item.get("authors", "")
            authors = [a.strip() for a in authors_str.split(";") if a.strip()][:10]
            
            # Publication date
            pub_date = item.get("date")
            pub_year = None
            if pub_date:
                try:
                    pub_year = int(pub_date.split("-")[0])
                except (ValueError, IndexError):
                    pass
            
            # Category/subject as journal substitute
            category = item.get("category", server)
            journal = f"{server.capitalize()} - {category}" if category else server.capitalize()
            
            # Source URL
            source_url = None
            if doi:
                source_url = f"https://www.{server}.org/content/{doi}"
            
            papers.append(PaperResult(
                doi=doi,
                title=title,
                abstract=abstract,
                authors=authors,
                journal=journal,
                pub_date=pub_date,
                publication_year=pub_year,
                source=f"{server}",
                source_url=source_url
            ))
        
        return papers
