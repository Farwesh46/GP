# BioNova AI - Multi-Source Biomedical Intelligence Pipeline

## 🧬 Overview

The **AI Intelligence Pipeline** is a new advanced feature of BioNova AI that extends the platform with AI-orchestrated multi-source biomedical research discovery. Built using **LangChain** for LLM integration and **LangGraph** for workflow orchestration, this pipeline aggregates, analyzes, and scores research papers from multiple authoritative sources.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        AI INTELLIGENCE PIPELINE                              │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌──────────────┐                                                           │
│  │   FastAPI    │  POST /ai/run-intelligence-pipeline                       │
│  │   Router     │  GET  /ai/pipeline-status/{run_id}                        │
│  └──────┬───────┘  GET  /ai/pipeline-results/{run_id}                       │
│         │                                                                    │
│         ▼                                                                    │
│  ┌──────────────────────────────────────────────────────────────────────┐   │
│  │                      LangGraph Workflow                               │   │
│  │                                                                       │   │
│  │  ┌─────────┐   ┌───────────┐   ┌──────────┐   ┌────────────┐         │   │
│  │  │ Collect │──▶│Deduplicate│──▶│ Clinical │──▶│    LLM     │         │   │
│  │  │ Papers  │   │           │   │  Filter  │   │  Analysis  │         │   │
│  │  └─────────┘   └───────────┘   └──────────┘   └────────────┘         │   │
│  │       │                              │               │                │   │
│  │       ▼                              ▼               ▼                │   │
│  │  ┌─────────┐   ┌───────────┐   ┌──────────┐   ┌────────────┐         │   │
│  │  │ PubMed  │   │  Europe   │   │ Clinical │   │  Semantic  │         │   │
│  │  │  Tool   │   │   PMC     │   │ Trials   │   │  Scholar   │         │   │
│  │  └─────────┘   └───────────┘   └──────────┘   └────────────┘         │   │
│  │  ┌─────────┐   ┌───────────┐                                          │   │
│  │  │CrossRef │   │ bioRxiv/  │                                          │   │
│  │  │  Tool   │   │ medRxiv   │                                          │   │
│  │  └─────────┘   └───────────┘                                          │   │
│  │                                                                       │   │
│  │  ┌─────────┐   ┌───────────┐   ┌──────────┐                          │   │
│  │  │ Scoring │──▶│   Store   │──▶│   End    │                          │   │
│  │  │  Node   │   │   Node    │   │   Node   │                          │   │
│  │  └─────────┘   └───────────┘   └──────────┘                          │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│  ┌────────────────────────────────────┐                                     │
│  │      MySQL Database (New Tables)    │                                    │
│  │  • ai_pipeline_runs                 │                                    │
│  │  • ai_processed_papers              │                                    │
│  └────────────────────────────────────┘                                     │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 🔌 Data Sources (LangChain Tools)

| Source | Description | Key Data |
|--------|-------------|----------|
| **PubMed** | NCBI's primary biomedical database | PMIDs, abstracts, full metadata |
| **Europe PMC** | European open access literature | PMC IDs, full-text availability |
| **ClinicalTrials.gov** | Clinical study registry | NCT IDs, trial phases, status |
| **Semantic Scholar** | AI-powered academic search | Citation counts, influential metrics |
| **CrossRef** | DOI metadata registry | Publisher info, reference counts |
| **bioRxiv/medRxiv** | Preprint servers | Cutting-edge research, preprints |

---

## 🔄 Pipeline Nodes

### 1️⃣ `collect_papers_node`
- Calls all 6 source tools concurrently
- Returns structured JSON for each paper
- Handles errors gracefully per-source

### 2️⃣ `deduplicate_node`
- Removes duplicates via exact DOI matching
- Uses fuzzy title similarity (85% threshold)
- Generates SHA256 dedup hash

### 3️⃣ `clinical_filter_node`
- LLM-powered clinical relevance assessment
- Uses heuristic pre-filtering for efficiency
- Confidence scoring (0.0 - 1.0)

### 4️⃣ `llm_analysis_node`
Extracts for each paper:
- **Clinical Summary**: 4-sentence structured summary
- **Study Type**: Classification (RCT, Meta-analysis, etc.)
- **Key Outcome**: Primary finding
- **Confidence Score**: AI certainty

### 5️⃣ `scoring_node`
Computes **Clinical Impact Score** (0-100):

| Component | Weight | Description |
|-----------|--------|-------------|
| Study Type | 25% | Meta-analysis > RCT > Observational |
| Recency | 20% | Current year papers score highest |
| Citations | 20% | Logarithmic scale for fairness |
| Trial Phase | 15% | Phase 4 > Phase 3 > Phase 2 |
| Journal Prestige | 10% | NEJM, Lancet, Nature = highest |
| User Relevance | 10% | Keyword matching to interests |

### 6️⃣ `store_node`
- Persists to `ai_processed_papers` table
- Links to `ai_pipeline_runs` for tracking
- Safe, additive schema only

### 7️⃣ `end_node`
- Finalizes pipeline state
- Returns processed intelligence

---

## 📡 API Endpoints

### Run Pipeline (Async)
```http
POST /ai/run-intelligence-pipeline
Authorization: Bearer <token>
Content-Type: application/json

{
  "keywords": ["oncology", "immunotherapy"],
  "therapeutic_areas": ["Oncology / Cancer"],
  "max_papers_per_source": 10,
  "days_back": 30
}
```

**Response:**
```json
{
  "success": true,
  "message": "Intelligence pipeline started",
  "run_id": "abc123-...",
  "status": "running"
}
```

### Run Pipeline (Synchronous)
```http
POST /ai/run-intelligence-pipeline-sync
```
Same request body, but waits for completion.

### Check Status
```http
GET /ai/pipeline-status/{run_id}
```

### Get Results
```http
GET /ai/pipeline-results/{run_id}?limit=20&min_score=50
```

### Top Papers (Global)
```http
GET /ai/top-papers?days=7&limit=20
```

### Recent Pipelines
```http
GET /ai/recent-pipelines?limit=10
```

### Available Sources
```http
GET /ai/sources
```

---

## 🗄️ Database Schema

### `ai_pipeline_runs`
| Column | Type | Description |
|--------|------|-------------|
| id | INT | Primary key |
| run_id | VARCHAR(50) | Unique run identifier |
| user_id | INT | Link to users table |
| keywords | JSON | Search keywords used |
| therapeutic_areas | JSON | Areas of interest |
| status | ENUM | PENDING, RUNNING, COMPLETED, FAILED |
| started_at | DATETIME | Execution start |
| completed_at | DATETIME | Execution end |
| total_papers_fetched | INT | Papers from all sources |
| unique_papers_after_dedup | INT | After deduplication |
| clinically_relevant_count | INT | After clinical filter |
| papers_stored | INT | Final stored count |
| source_counts | JSON | Breakdown by source |
| errors | JSON | Any errors encountered |

### `ai_processed_papers`
| Column | Type | Description |
|--------|------|-------------|
| id | INT | Primary key |
| pipeline_run_id | INT | FK to ai_pipeline_runs |
| doi | VARCHAR(255) | Digital Object Identifier |
| pmid | VARCHAR(20) | PubMed ID |
| pmc_id | VARCHAR(20) | PubMed Central ID |
| source | VARCHAR(50) | Origin source |
| title | TEXT | Paper title |
| abstract | LONGTEXT | Full abstract |
| authors | JSON | Author list |
| journal | VARCHAR(500) | Publication venue |
| pub_date | VARCHAR(50) | Publication date |
| citation_count | INT | Number of citations |
| trial_phase | VARCHAR(50) | Clinical trial phase |
| study_type | ENUM | Classified study type |
| clinical_summary | LONGTEXT | AI-generated summary |
| key_outcome | TEXT | Primary finding |
| ai_confidence_score | FLOAT | AI confidence (0-1) |
| clinical_impact_score | FLOAT | Impact score (0-100) |
| is_clinically_relevant | BOOLEAN | Relevance flag |

---

## 🚀 Usage Example

```python
import httpx

# Start pipeline
async with httpx.AsyncClient() as client:
    response = await client.post(
        "http://localhost:8000/ai/run-intelligence-pipeline",
        headers={"Authorization": "Bearer <token>"},
        json={
            "keywords": ["breast cancer", "immunotherapy"],
            "max_papers_per_source": 15,
            "days_back": 60
        }
    )
    run_id = response.json()["run_id"]

# Check status (poll until completed)
status = await client.get(f"http://localhost:8000/ai/pipeline-status/{run_id}")

# Get results
results = await client.get(
    f"http://localhost:8000/ai/pipeline-results/{run_id}",
    params={"min_score": 60, "limit": 20}
)
```

---

## ⚙️ Configuration

The pipeline uses existing BioNova AI configuration:

| Variable | Default | Description |
|----------|---------|-------------|
| OLLAMA_BASE_URL | http://127.0.0.1:11434 | Ollama LLM endpoint |
| OLLAMA_MODEL | llama3.1:8b | LLM model for analysis |
| DATABASE_URL | mysql+aiomysql://... | Database connection |

---

## 📦 Dependencies Added

```txt
langchain>=0.2.0
langchain-core>=0.2.0
langchain-community>=0.2.0
langgraph>=0.1.0
```

---

## 🔒 Non-Breaking Design

✅ **New tables only** - No modifications to existing schema  
✅ **New router only** - Existing API routes unchanged  
✅ **New module** - Isolated in `app/ai_intelligence_pipeline/`  
✅ **Background tasks** - Does not block existing APIs  
✅ **Optional auth** - Some endpoints work for anonymous users  

---

## 📁 File Structure

```
backend/app/ai_intelligence_pipeline/
├── __init__.py                 # Module exports
├── graph.py                    # LangGraph workflow
├── models.py                   # SQLAlchemy models
├── prompts.py                  # LangChain prompt templates
├── scoring.py                  # Clinical Impact Score algorithm
└── tools/
    ├── __init__.py             # Tool exports
    ├── base.py                 # Base tool classes
    ├── pubmed_tool.py          # PubMed API
    ├── europe_pmc_tool.py      # Europe PMC API
    ├── clinical_trials_tool.py # ClinicalTrials.gov API
    ├── semantic_scholar_tool.py# Semantic Scholar API
    ├── crossref_tool.py        # CrossRef API
    └── biorxiv_tool.py         # bioRxiv/medRxiv API

backend/app/routers/
└── intelligence_pipeline_router.py  # FastAPI endpoints

backend/migrations/
└── ai_intelligence_pipeline.sql     # Reference migration
```

---

**Document Version**: 1.0.0  
**Last Updated**: January 2026  
**Status**: Production Ready
