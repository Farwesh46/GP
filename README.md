# Full Stack PubMed Monitor

Production-ready stack:
- Backend: FastAPI + SQLite (async) + JWT auth
- Frontend: Next.js (App Router, TypeScript) + NextAuth (Credentials) + Tailwind
- Auth: Frontend issues HS256 JWT with shared secret; backend verifies on protected routes.

## Run Backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
set JWT_SECRET=change-me  # or export on Unix
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## Run Frontend
```bash
cd frontend
cp .env.local.example .env.local
# set AUTH_USERNAME / AUTH_PASSWORD (for login) and JWT_SECRET (must match backend)
npm install
npm run dev
```
App available at http://localhost:3000.

## Auth Flow
1. NextAuth Credentials provider validates username/password from env.
2. On success, JWT signed with `JWT_SECRET` is stored in session as `accessToken`.
3. Axios client attaches `Authorization: Bearer <token>` to backend calls.
4. FastAPI `verify_jwt_token` validates token for `/pubmed/search` and `/pubmed/{pmid}`.

## Key Paths
- Backend: `backend/main.py`, `backend/app/auth.py`
- Frontend: `frontend/app/api/auth/[...nextauth]/route.ts`, `frontend/app/search/page.tsx`, `frontend/app/paper/[pmid]/page.tsx`

## Notes
- Keep Ollama running with `phi3` model for classification.
- Ensure `JWT_SECRET` matches on both sides.
# PubMed Monitor

Automated monitoring pipeline that queries PubMed, classifies new papers with local LLMs (Ollama), summarizes relevant findings, and notifies stakeholders by email on a fixed schedule.

## Features
- FastAPI REST API with health, monitoring, PubMed search, AI, and stats endpoints.
- APScheduler jobs (09:00, 14:00, 18:30 UTC by default).
- Async PubMed integration (httpx) with deduplication in SQLite via SQLAlchemy 2.0.
- Dual LLM workflow: Phi-3 for relevance, Mistral for summaries (Ollama).
- Topic-to-stakeholder matching and HTML email notifications (SMTP).
- Configuration via `.env`, production-ready logging, and system smoke tests.

## Quickstart
1. Install dependencies: `pip install -r requirements.txt`
2. Copy env: `cp .env.example .env` and fill SMTP + PUBMED_EMAIL + OLLAMA_BASE_URL.
3. Start Ollama and pull models: `ollama pull phi3` and `ollama pull mistral`.
4. Run the API: `./run.sh` (or `uvicorn main:app --reload` on Windows).
5. Visit `http://localhost:8000/docs` for interactive API docs.

## Key Commands
- Manual monitor run: `curl -X POST http://localhost:8000/monitor/run`
- Check status: `curl http://localhost:8000/monitor/status`
- Test email: `curl -X POST "http://localhost:8000/email/test?recipient=you@example.com"`
- Tests: `pytest`

See `SETUP_GUIDE.md` for detailed configuration and troubleshooting. `PROJECT_SUMMARY.md` captures the full architecture and checklist.
"# GraduationProjectV1" 
