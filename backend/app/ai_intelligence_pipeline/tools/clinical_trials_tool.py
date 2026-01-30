"""
ClinicalTrials.gov API Tool for LangChain
Fetches clinical trial data from clinicaltrials.gov.
"""
from typing import Type, Optional
from datetime import datetime, timedelta
import httpx
from pydantic import BaseModel, Field
from langchain_core.tools import BaseTool
from langchain_core.callbacks import CallbackManagerForToolRun

from .base import PaperResult, ToolSearchInput


class ClinicalTrialsSearchInput(ToolSearchInput):
    """Extended input for ClinicalTrials.gov-specific options."""
    status: list[str] = Field(
        default_factory=lambda: ["RECRUITING", "ACTIVE_NOT_RECRUITING", "COMPLETED"],
        description="Trial statuses to filter: RECRUITING, ACTIVE_NOT_RECRUITING, COMPLETED, etc."
    )
    phases: list[str] = Field(
        default_factory=list,
        description="Trial phases to filter: PHASE1, PHASE2, PHASE3, PHASE4"
    )


class ClinicalTrialsTool(BaseTool):
    """
    LangChain tool for searching ClinicalTrials.gov.
    Uses the new v2 API for clinical trial data.
    """
    name: str = "clinical_trials_search"
    description: str = """Search ClinicalTrials.gov for clinical trial information.
    Returns trial data including NCT ID, status, phase, conditions, and interventions.
    Best for: Active/recruiting trials, trial design information, safety/efficacy data.
    """
    args_schema: Type[BaseModel] = ClinicalTrialsSearchInput
    
    base_url: str = "https://clinicaltrials.gov/api/v2"
    
    def _run(
        self,
        keywords: list[str],
        max_results: int = 10,
        days_back: int = 30,
        status: list[str] = None,
        phases: list[str] = None,
        run_manager: Optional[CallbackManagerForToolRun] = None
    ) -> dict:
        """Synchronous run."""
        import asyncio
        return asyncio.run(self._arun(keywords, max_results, days_back, status, phases))
    
    async def _arun(
        self,
        keywords: list[str],
        max_results: int = 10,
        days_back: int = 30,
        status: list[str] = None,
        phases: list[str] = None,
        run_manager: Optional[CallbackManagerForToolRun] = None
    ) -> dict:
        """Async search of ClinicalTrials.gov."""
        try:
            # Default status filter
            if status is None:
                status = ["RECRUITING", "ACTIVE_NOT_RECRUITING", "COMPLETED"]
            
            async with httpx.AsyncClient(timeout=30.0, follow_redirects=True, trust_env=False) as client:
                # Build query parameters for v2 API
                # https://clinicaltrials.gov/data/api/v2/studies
                query_str = " OR ".join(keywords)
                params = {
                    "query.term": query_str,
                    "pageSize": max_results,
                    "format": "json",
                    # "fields": "NCTId,BriefTitle,OfficialTitle,BriefSummary,OverallStatus,Phase,StartDate,CompletionDate,LeadSponsorName,Condition,InterventionName,LocationCity,LocationCountry"
                }
                
                # Add status filter
                if status:
                    params["filter.overallStatus"] = ",".join(status)
                
                # Add phase filter
                if phases:
                    params["filter.phase"] = ",".join(phases)
                
                headers = {
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
                    "Accept": "application/json"
                }

                response = await client.get(
                    f"{self.base_url}/studies",
                    params=params,
                    headers=headers
                )
                response.raise_for_status()
                data = response.json()
                
                papers = self._parse_response(data)
                
                return {
                    "success": True,
                    "source": "clinical_trials",
                    "count": len(papers),
                    "papers": [p.model_dump() for p in papers]
                }
                
        except Exception as e:
            return {
                "success": False,
                "source": "clinical_trials",
                "error": str(e),
                "papers": []
            }
    
    def _parse_response(self, data: dict) -> list[PaperResult]:
        """Parse ClinicalTrials.gov JSON response."""
        papers = []
        
        studies = data.get("studies", [])
        
        for study in studies:
            protocol = study.get("protocolSection", {})
            id_module = protocol.get("identificationModule", {})
            status_module = protocol.get("statusModule", {})
            design_module = protocol.get("designModule", {})
            description_module = protocol.get("descriptionModule", {})
            sponsor_module = protocol.get("sponsorCollaboratorsModule", {})
            
            # NCT ID
            nct_id = id_module.get("nctId")
            
            # Title
            title = id_module.get("officialTitle") or id_module.get("briefTitle", "No title")
            
            # Abstract (Brief Summary)
            abstract = description_module.get("briefSummary")
            
            # Status and Phase
            trial_status = status_module.get("overallStatus")
            
            # Phase extraction
            phases = design_module.get("phases", [])
            trial_phase = phases[0] if phases else None
            
            # Map phase to standard format
            phase_mapping = {
                "PHASE1": "Phase 1",
                "PHASE2": "Phase 2", 
                "PHASE3": "Phase 3",
                "PHASE4": "Phase 4",
                "EARLY_PHASE1": "Early Phase 1",
                "NA": None
            }
            trial_phase = phase_mapping.get(trial_phase, trial_phase)
            
            # Dates
            start_date = status_module.get("startDateStruct", {}).get("date")
            pub_date = start_date
            pub_year = None
            if start_date:
                try:
                    # Parse various date formats
                    if len(start_date) >= 4:
                        pub_year = int(start_date[:4])
                except (ValueError, IndexError):
                    pass
            
            # Sponsor as "author"
            authors = []
            lead_sponsor = sponsor_module.get("leadSponsor", {})
            if lead_sponsor:
                sponsor_name = lead_sponsor.get("name")
                if sponsor_name:
                    authors.append(sponsor_name)
            
            # Source URL
            source_url = f"https://clinicaltrials.gov/study/{nct_id}" if nct_id else None
            
            papers.append(PaperResult(
                source_id=nct_id,
                nct_id=nct_id,
                title=title,
                abstract=abstract,
                authors=authors,
                journal="ClinicalTrials.gov",
                pub_date=pub_date,
                publication_year=pub_year,
                source="clinical_trials",
                source_url=source_url,
                trial_phase=trial_phase,
                trial_status=trial_status
            ))
        
        return papers
