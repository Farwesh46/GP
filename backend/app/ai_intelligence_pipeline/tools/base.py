"""
Base Tool Configuration for Biomedical Data Sources
"""
from typing import Type, Any, Optional
from pydantic import BaseModel, Field
from langchain_core.tools import BaseTool

# Common paper schema for tool outputs
class PaperResult(BaseModel):
    """Standard schema for paper results from any source."""
    
    # Identifiers
    doi: Optional[str] = None
    pmid: Optional[str] = None
    pmc_id: Optional[str] = None
    source_id: Optional[str] = None
    
    # Basic Metadata
    title: str
    abstract: Optional[str] = None
    authors: list[str] = Field(default_factory=list)
    journal: Optional[str] = None
    pub_date: Optional[str] = None
    publication_year: Optional[int] = None
    
    # Source Info
    source: str  # "pubmed", "europe_pmc", etc.
    source_url: Optional[str] = None
    
    # Impact Metrics
    citation_count: int = 0
    
    # Clinical Trial Specific
    trial_phase: Optional[str] = None
    trial_status: Optional[str] = None
    nct_id: Optional[str] = None


class ToolSearchInput(BaseModel):
    """Input schema for tool searches."""
    keywords: list[str] = Field(description="List of therapeutic/research keywords to search")
    max_results: int = Field(default=10, description="Maximum number of results to return")
    days_back: int = Field(default=30, description="Number of days to look back for papers")


class BaseSourceTool(BaseTool):
    """
    Base class for all biomedical source tools.
    Provides common functionality and error handling.
    """
    name: str = "base_source_tool"
    description: str = "Base biomedical source tool"
    args_schema: Type[BaseModel] = ToolSearchInput
    
    def _handle_error(self, error: Exception, source: str) -> dict:
        """Standard error response format."""
        return {
            "success": False,
            "source": source,
            "error": str(error),
            "papers": []
        }
    
    def _format_success(self, papers: list[PaperResult], source: str) -> dict:
        """Standard success response format."""
        return {
            "success": True,
            "source": source,
            "count": len(papers),
            "papers": [p.model_dump() for p in papers]
        }
