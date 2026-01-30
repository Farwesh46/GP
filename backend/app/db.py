"""
Database connection and session management for PubMed Monitor.
"""
from __future__ import annotations
import os
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base

# Get base settings
from app.config import get_settings
settings = get_settings()

# Async Engine for MySQL
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True
)

# Session factory
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False
)

Base = declarative_base()

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency for getting async database sessions."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except:
            await session.rollback()
            raise
        finally:
            await session.close()

async def init_db():
    """Initialize database tables."""
    # Import all models to ensure they're registered with Base.metadata
    from app import models  # noqa: F401 - Existing models
    from app.ai_intelligence_pipeline import models as ai_models  # noqa: F401 - New AI pipeline models
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
