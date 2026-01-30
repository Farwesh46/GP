# BioNova AI Backend - Scientific Literature Monitoring Pipeline

Powered by **Agilisium Consulting**

## Stack
- **FastAPI** (Python 3.11+)
- **MySQL** (SQLAlchemy async + aiomysql)
- **PubMed E-utilities** integration
- **Ollama (Llama 3.1:8b-instruct)** for AI Insights
- **NextAuth.js** compatible JWT Authentication

## Core Features
- **AI Insight Engine**: Summarizes, analyzes clinical significance, and calculates relevance scores.
- **PMID & Query Search**: Dual-mode search for specific IDs or general research prompts.
- **Premium Stakeholder Monitoring**: Automated alerts and preference matching for premium users.
- **Yahoo Mail Integration**: Automated email notifications for new matching research.

## Project Structure
```
backend/
├── app/
│   ├── routers/        # API endpoints (Auth, AI, Premium)
│   ├── models.py       # SQLAlchemy database models
│   ├── db.py           # Database connection & session
│   ├── ai_pipeline.py  # Core AI & Search logic
│   └── ollama_client.py # Local LLM interface
├── main.py             # Application entry point
├── .env                # Environment configuration
└── requirements.txt    # Python dependencies
```

## Run Locally
1. **Navigate to backend:**
   ```bash
   cd backend
   ```
2. **Setup Environment:**
   ```bash
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. **Configure .env:** Ensure `DATABASE_URL`, `MAIL_PASSWORD`, and `PUBMED_EMAIL` are set.
4. **Start Server:**
   ```bash
   uvicorn main:app --reload
   ```

## Verification
- Health Check: `http://localhost:8000/`
- API Docs: `http://localhost:8000/docs`
