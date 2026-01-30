"""
PubMed API Tool for LangChain
Fetches papers from NCBI PubMed database.
"""
from typing import Type, Optional
from datetime import datetime, timedelta
import httpx
import xml.etree.ElementTree as ET
from pydantic import BaseModel, Field
from langchain_core.tools import BaseTool
from langchain_core.callbacks import CallbackManagerForToolRun

from .base import PaperResult, ToolSearchInput


class PubMedSearchInput(ToolSearchInput):
    """Extended input for PubMed-specific options."""
    publication_types: list[str] = Field(
        default_factory=list,
        description="Filter by publication types: Clinical Trial, Meta-Analysis, etc."
    )


class PubMedTool(BaseTool):
    """
    LangChain tool for searching PubMed via NCBI E-utilities API.
    """
    name: str = "pubmed_search"
    description: str = """Search PubMed for biomedical research papers.
    Returns papers with titles, abstracts, PMIDs, and publication metadata.
    Best for: Primary biomedical literature, clinical studies, peer-reviewed research.
    """
    args_schema: Type[BaseModel] = PubMedSearchInput
    
    base_url: str = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
    email: str = "bionova-ai@agilisium.com"  # Required by NCBI
    
    def _run(
        self,
        keywords: list[str],
        max_results: int = 10,
        days_back: int = 30,
        publication_types: list[str] = None,
        run_manager: Optional[CallbackManagerForToolRun] = None
    ) -> dict:
        """Synchronous run - not recommended for this API."""
        import asyncio
        return asyncio.run(self._arun(keywords, max_results, days_back, publication_types))
    
    async def _arun(
        self,
        keywords: list[str],
        max_results: int = 10,
        days_back: int = 30,
        publication_types: list[str] = None,
        run_manager: Optional[CallbackManagerForToolRun] = None
    ) -> dict:
        """Async search of PubMed."""
        try:
            # Build search query
            query_parts = [f'"{kw}"[Title/Abstract]' for kw in keywords]
            query = " OR ".join(query_parts)
            
            # Add date filter
            min_date = (datetime.now() - timedelta(days=days_back)).strftime("%Y/%m/%d")
            max_date = datetime.now().strftime("%Y/%m/%d")
            query += f" AND ({min_date}:{max_date}[Date - Publication])"
            
            # Add publication type filters
            if publication_types:
                pt_filters = " OR ".join([f'"{pt}"[Publication Type]' for pt in publication_types])
                query += f" AND ({pt_filters})"
            
            async with httpx.AsyncClient(timeout=30.0, trust_env=False) as client:
                # Step 1: Search for PMIDs
                search_params = {
                    "db": "pubmed",
                    "term": query,
                    "retmax": max_results,
                    "retmode": "json",
                    "email": self.email,
                    "sort": "relevance"
                }
                
                search_response = await client.get(
                    f"{self.base_url}/esearch.fcgi",
                    params=search_params
                )
                search_response.raise_for_status()
                search_data = search_response.json()
                
                pmids = search_data.get("esearchresult", {}).get("idlist", [])
                
                if not pmids:
                    return {
                        "success": True,
                        "source": "pubmed",
                        "count": 0,
                        "papers": []
                    }
                
                # Step 2: Fetch details for PMIDs
                fetch_params = {
                    "db": "pubmed",
                    "id": ",".join(pmids),
                    "retmode": "xml",
                    "email": self.email
                }
                
                fetch_response = await client.get(
                    f"{self.base_url}/efetch.fcgi",
                    params=fetch_params
                )
                fetch_response.raise_for_status()
                
                # Parse XML response
                papers = self._parse_pubmed_xml(fetch_response.text)
                
                return {
                    "success": True,
                    "source": "pubmed",
                    "count": len(papers),
                    "papers": [p.model_dump() for p in papers]
                }
                
        except Exception as e:
            return {
                "success": False,
                "source": "pubmed",
                "error": str(e),
                "papers": []
            }
    
    def _parse_pubmed_xml(self, xml_text: str) -> list[PaperResult]:
        """Parse PubMed XML response into PaperResult objects."""
        papers = []
        
        try:
            root = ET.fromstring(xml_text)
            
            for article in root.findall(".//PubmedArticle"):
                medline = article.find(".//MedlineCitation")
                if medline is None:
                    continue
                
                pmid_elem = medline.find(".//PMID")
                pmid = pmid_elem.text if pmid_elem is not None else None
                
                article_data = medline.find(".//Article")
                if article_data is None:
                    continue
                
                # Title
                title_elem = article_data.find(".//ArticleTitle")
                title = title_elem.text if title_elem is not None else "No title"
                
                # Abstract
                abstract_parts = []
                abstract_elem = article_data.find(".//Abstract")
                if abstract_elem is not None:
                    for abstract_text in abstract_elem.findall(".//AbstractText"):
                        if abstract_text.text:
                            label = abstract_text.get("Label", "")
                            text = abstract_text.text
                            if label:
                                abstract_parts.append(f"{label}: {text}")
                            else:
                                abstract_parts.append(text)
                abstract = " ".join(abstract_parts) if abstract_parts else None
                
                # Authors
                authors = []
                author_list = article_data.find(".//AuthorList")
                if author_list is not None:
                    for author in author_list.findall(".//Author"):
                        last_name = author.find("LastName")
                        fore_name = author.find("ForeName")
                        if last_name is not None:
                            name = last_name.text
                            if fore_name is not None:
                                name = f"{fore_name.text} {name}"
                            authors.append(name)
                
                # Journal
                journal_elem = article_data.find(".//Journal/Title")
                journal = journal_elem.text if journal_elem is not None else None
                
                # Publication Date
                pub_date_elem = article_data.find(".//Journal/JournalIssue/PubDate")
                pub_date = None
                pub_year = None
                if pub_date_elem is not None:
                    year = pub_date_elem.find("Year")
                    month = pub_date_elem.find("Month")
                    day = pub_date_elem.find("Day")
                    if year is not None:
                        pub_year = int(year.text)
                        pub_date = year.text
                        if month is not None:
                            pub_date += f"-{month.text}"
                            if day is not None:
                                pub_date += f"-{day.text}"
                
                # DOI
                doi = None
                article_ids = article.findall(".//ArticleIdList/ArticleId")
                for aid in article_ids:
                    if aid.get("IdType") == "doi":
                        doi = aid.text
                        break
                
                papers.append(PaperResult(
                    pmid=pmid,
                    doi=doi,
                    title=title,
                    abstract=abstract,
                    authors=authors[:10],  # Limit to first 10 authors
                    journal=journal,
                    pub_date=pub_date,
                    publication_year=pub_year,
                    source="pubmed",
                    source_url=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/" if pmid else None
                ))
                
        except ET.ParseError as e:
            print(f"PubMed XML parsing error: {e}")
        
        return papers
