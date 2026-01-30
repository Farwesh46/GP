"""
PubMed client for fetching biomedical paper metadata via NCBI E-utilities.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Optional
import httpx
import xml.etree.ElementTree as ET
from app.config import get_settings

settings = get_settings()

NCBI_BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
NCBI_PARAMS = {
    "db": "pubmed",
    "tool": "ai-pubmed-monitor",
    "email": settings.PUBMED_EMAIL,
}

@dataclass
class PubMedPaper:
    pmid: str
    title: str
    abstract: str
    journal: str
    pub_date: Optional[str]

    @property
    def url(self) -> str:
        return f"https://pubmed.ncbi.nlm.nih.gov/{self.pmid}/"

async def fetch_recent_pmids(query: str, max_results: int = 10, reldate: Optional[int] = None) -> List[str]:
    """Fetches a list of PMIDs for the given query."""
    params = {
        **NCBI_PARAMS,
        "term": query,
        "retmode": "json",
        "retmax": max_results,
        "sort": "pub+date",
    }
    
    if reldate:
        params["datetype"] = "pdat"
        params["reldate"] = reldate
    
    async with httpx.AsyncClient(timeout=30.0, trust_env=False) as client:
        r = await client.get(f"{NCBI_BASE}/esearch.fcgi", params=params)
        r.raise_for_status()
        return r.json().get("esearchresult", {}).get("idlist", [])

async def fetch_details_for_pmids(pmids: List[str]) -> List[PubMedPaper]:
    """Fetches full metadata and abstracts for a list of PMIDs."""
    if not pmids:
        return []

    ids = ",".join(pmids)
    
    async with httpx.AsyncClient(timeout=60.0, trust_env=False) as client:
        # 1. Fetch Summary for basic metadata
        sr = await client.get(
            f"{NCBI_BASE}/esummary.fcgi",
            params={**NCBI_PARAMS, "id": ids, "retmode": "json"},
        )
        sr.raise_for_status()
        summary_data = sr.json().get("result", {})

        # 2. Fetch XML for full abstracts
        fr = await client.get(
            f"{NCBI_BASE}/efetch.fcgi",
            params={**NCBI_PARAMS, "id": ids, "retmode": "xml"},
        )
        fr.raise_for_status()
        abstracts = extract_abstracts(fr.text)

        papers = []
        for pmid in pmids:
            s = summary_data.get(pmid, {})
            papers.append(
                PubMedPaper(
                    pmid=pmid,
                    title=s.get("title", "Unknown Title"),
                    journal=s.get("fulljournalname", "Unknown Journal"),
                    pub_date=s.get("pubdate", "Unknown Date"),
                    abstract=abstracts.get(pmid, ""),
                )
            )
        return papers

def extract_abstracts(xml_text: str) -> Dict[str, str]:
    """Extracts abstracts from PubMed XML response."""
    try:
        root = ET.fromstring(xml_text)
        out = {}
        for article in root.findall(".//PubmedArticle"):
            pmid_elem = article.find(".//PMID")
            if pmid_elem is None:
                continue
            pmid = pmid_elem.text
            
            abstract_texts = article.findall(".//AbstractText")
            pmid_abstract = ""
            for text_elem in abstract_texts:
                label = text_elem.get("Label")
                text = "".join(text_elem.itertext()).strip()
                if label:
                    pmid_abstract += f"**{label}**: {text}\n"
                else:
                    pmid_abstract += f"{text}\n"
            
            out[pmid] = pmid_abstract.strip()
        return out
    except Exception:
        return {}
