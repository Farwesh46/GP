# BioNova AI – Technical Documentation
## Scientific Literature Monitoring & Intelligence Platform
**Powered by Agilisium Consulting**

---

## 1. Executive Summary & Core Ideology

**BioNova AI** is an enterprise-grade AI-powered platform designed for medical professionals, researchers, and pharmaceutical stakeholders. Its core mission is to solve "Information Overload" in the medical field by autonomously monitoring thousands of newly published papers on PubMed and delivering personalized, high-value clinical insights directly to the user.

### The Ideology:
- **Precision**: Moving beyond keyword matching to semantic AI understanding.
- **Efficiency**: Reducing hours of manual research into a 30-second daily brief.
- **Clinical Relevance**: Filtering "noise" to focus on study types that impact patient care (Clinical Trials, Meta-analyses, etc.).

---

## 2. System Architecture

BioNova AI follows a modern, decoupled architecture designed for speed and scalability.

```mermaid
graph TD
    User((User)) -->|Interacts| Frontend[Next.js Web Interface]
    Frontend -->|Auth / API Requests| Backend[FastAPI Research Engine]
    
    subgraph "Core Backend Services"
        Backend -->|Query| PubMed[NCBI PubMed API]
        Backend -->|User Data| DB[(MySQL Database)]
        Backend -->|Compute| AI[Ollama Local LLM]
        Backend -->|Notify| SMTP[Mail Server]
    end

    PubMed -->|XML/JSON Feed| Backend
    AI -->|Structured Insights| Backend
    DB -->|Persistence| Backend
```

### Components:
1.  **Frontend (Next.js 14)**: A responsive, professional medical dashboard built with React and Tailwind CSS.
2.  **Backend (FastAPI)**: An asynchronous Python workspace that orchestrates the data pipeline.
3.  **Intelligence Layer (Ollama)**: Utilizes local LLMs (Llama 3.1 / DeepSeek) to ensure data privacy and high-speed processing without external API costs.
4.  **Database (MySQL)**: Stores user profiles, historical searches, processed papers, and subscription states.

---

## 3. Core Logic & Business Workflows

### 3.1. The "Real-Time Pipeline" Logic
When a user updates their "Therapeutic Areas of Interest" (e.g., Oncology, Cardiology), the system triggers a background workflow:

1.  **Keyword Expansion**: The system maps IDs (e.g., `cardiology`) to a set of clinical keywords (`heart`, `cardiac`, `cvd`).
2.  **PubMed Pulse**: The engine fetches the 10 most recent papers published in the last 30 days matching those terms.
3.  **AI Orchestration**:
    - **Summarization**: The LLM reads the abstract and generates a 4-sentence clinical summary.
    - **Classification**: Detects study types (RCT, Review, etc.) and calculates a "Relevance Score."
4.  **Persistence**: Results are saved to the database for the Dashboard view.
5.  **Notification**: A formatted plain-text intelligence update is sent via SMTP.

### 3.2. Background Tasking (Optimization)
To maintain a "snappy" UI, the research pipeline runs as a **FastAPI Background Task**. This allows the user to save settings instantly while the heavy AI compute runs asynchronously.

---

## 4. End-to-End Workflow: A Step-by-Step Journey

### Step 1: Authentication & Onboarding
Users register and log in via **NextAuth.js**. The system initializes a default profile and checks subscription status (Basic vs. Premium).

### Step 2: Preference Configuration
In the **Account Settings**, the user selects therapeutic domains and chooses an alert frequency (Instant, Daily, Weekly).

### Step 3: Global Search & Local History
Users can search for specific medical topics or PMIDs. The system stores this in **SearchHistory**, which feeds the "Personalized Recommendations" widget.

### Step 4: The Intelligence Digest
The system delivers a "Highly Relevant Evidence" feed on the dashboard. Each paper includes:
- **Clinical Insight**: What the study means for medical practice.
- **Confidence Score**: AI's certainty in its analysis.
- **Direct Link**: Seamless transition to the original publication.

---

## 5. Technical Stack Details

| Layer | Technology |
| :--- | :--- |
| **Frontend Framework** | Next.js 14 (App Router) |
| **Styling** | Tailwind CSS (Enterprise Theme) |
| **State Management** | React Hooks + NextAuth Session |
| **API Client** | Axios (with interceptors) |
| **Backend Framework** | FastAPI (Asynchronous) |
| **ORM** | SQLAlchemy 2.0 (Async Components) |
| **Database** | MySQL 8.0 |
| **AI LLM** | Ollama (Llama 3.1 8B / DeepSeek R1) |
| **Email Protocol** | SMTP (aiosmtplib) |

---

## 6. Database Schema Design

The system utilizes five core tables:
- **`users`**: Auth credentials and role management.
- **`papers`**: Cached PubMed data, AI summaries, and relevance ratings.
- **`alert_preferences`**: JSON-stored therapeutic IDs and frequency flags.
- **`subscriptions`**: Expiry dates and member levels.
- **`search_history`**: Tracks user behavior for the recommendation engine.

---

## 7. Security & Privacy
- **JWT Protection**: All API endpoints require a valid Bearer token.
- **Local AI Compute**: Unlike OpenAI-based systems, BioNova AI processes clinical abstracts locally, ensuring no sensitive research data leaves the server environment.
- **SQL Injection Guard**: Uses SQLAlchemy parameterized queries.

---

## 8. Development & Deployment
- **Backend Setup**: Python 3.11 environment with `uvicorn` runner.
- **Frontend Setup**: Node.js ecosystem with `npm run dev`.
- **LLM Setup**: `ollama serve` with the specified model pre-pulled.

---
**Document Version**: 1.0.4  
**Last Updated**: January 2026  
**Status**: Production Ready
