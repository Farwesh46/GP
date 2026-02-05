"""
Main FastAPI application entry point for BioNova AI.
"""
from __future__ import annotations
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from app.db import init_db
from app.routers import auth_router, premium_router, ai_router, history_router, search_router, preferences_router, subscription_router, chatbot_router
from app.routers import intelligence_pipeline_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan event handler for startup and shutdown."""
    # Startup: Ensure database tables exist and are migrated
    await init_db()
    yield

app = FastAPI(
    title="BioNova AI — Scientific Literature Monitoring Pipeline",
    description="Powered by Agilisium Consulting",
    lifespan=lifespan
)

# CORS Middleware for Frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://0.0.0.0:3000",
    ], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(auth_router.router)
app.include_router(premium_router.router)
app.include_router(ai_router.router)
app.include_router(history_router.router)
app.include_router(search_router.router)
app.include_router(preferences_router.router)
app.include_router(subscription_router.router)
app.include_router(intelligence_pipeline_router.router)
app.include_router(chatbot_router.router)

@app.get("/")
async def root():
    return {
        "status": "online",
        "service": "BioNova AI Research Engine",
        "branding": "Powered by Agilisium Consulting"
    }
