from __future__ import annotations
import enum
from datetime import datetime
from typing import List, Optional
from sqlalchemy import Column, Integer, String, Text, Boolean, Float, DateTime, ForeignKey, Enum, JSON, text, func
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.mysql import LONGTEXT
from app.db import Base

class UserRole(enum.Enum):
    """User roles for the system."""
    BASIC = "BASIC"
    PREMIUM = "PREMIUM"

class AlertFrequency(enum.Enum):
    """Frequencies for alerts."""
    INSTANT = "INSTANT"
    DAILY = "DAILY"
    WEEKLY = "WEEKLY"
    MONTHLY = "MONTHLY"
    YEARLY = "YEARLY"

class SubscriptionStatus(enum.Enum):
    """Status of user subscription."""
    ACTIVE = "ACTIVE"
    EXPIRED = "EXPIRED"
    CANCELLED = "CANCELLED"

class User(Base):
    """
    User model for authentication and role-based access.
    """
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=True)
    role = Column(Enum(UserRole), default=UserRole.BASIC, nullable=False)
    is_active = Column(Boolean, default=True, server_default=text("1"), nullable=False)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    preferences = relationship("AlertPreference", back_populates="user", uselist=False, lazy="selectin")
    subscription = relationship("Subscription", back_populates="user", uselist=False, lazy="selectin")

    def __repr__(self) -> str:
        return f"<User(email={self.email}, role={self.role})>"

class Paper(Base):
    """
    Scientific paper model for storing PubMed research and AI analysis.
    """
    __tablename__ = "papers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    pmid = Column(String(20), unique=True, nullable=False, index=True)
    title = Column(Text, nullable=True)
    abstract = Column(LONGTEXT, nullable=True) 
    journal = Column(String(500), nullable=True)
    pub_date = Column(String(50), nullable=True)
    
    # AI Analysis Fields
    ai_summary = Column(LONGTEXT, nullable=True)
    ai_insight = Column(LONGTEXT, nullable=True)
    is_relevant = Column(Boolean, default=False)
    
    # New AI Scoring Fields
    relevance_rating = Column(String(50), nullable=True)  # e.g., "High", "Medium", "Low"
    confidence_score = Column(Float, nullable=True)     # 0.0 to 1.0
    matching_rate = Column(Float, nullable=True)        # Percentage (0-100)
    
    # Detailed AI Insights
    why_it_matters = Column(LONGTEXT, nullable=True)
    clinical_significance = Column(LONGTEXT, nullable=True)
    research_impact = Column(LONGTEXT, nullable=True)
    
    # Search Isolation
    search_session_id = Column(String(50), nullable=True, index=True)
    
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    def __repr__(self) -> str:
        return f"<Paper(pmid={self.pmid}, title={self.title[:30]}...)>"

    @property
    def pubmed_url(self) -> str:
        """Helper to generate PubMed link."""
        return f"https://pubmed.ncbi.nlm.nih.gov/{self.pmid}/"

class AlertPreference(Base):
    """
    User preferences for medical field alerts.
    """
    __tablename__ = "alert_preferences"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    therapeutic_areas = Column(JSON, nullable=True)  # List of strings: ["Heart", "Lungs", etc.]
    frequency = Column(Enum(AlertFrequency), default=AlertFrequency.DAILY, nullable=False)
    is_active = Column(Boolean, default=True, server_default=text("1"), nullable=False)
    last_alert_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)

    user = relationship("User", back_populates="preferences", lazy="selectin")

class Subscription(Base):
    """
    User subscription details.
    """
    __tablename__ = "subscriptions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    status = Column(Enum(SubscriptionStatus), default=SubscriptionStatus.ACTIVE, nullable=False)
    started_at = Column(DateTime, server_default=func.now(), nullable=False)
    expires_at = Column(DateTime, nullable=True)
    cancelled_at = Column(DateTime, nullable=True)
    
    user = relationship("User", back_populates="subscription", lazy="selectin")

class NotificationHistory(Base):
    """
    History of alerts sent to users.
    """
    __tablename__ = "notification_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    pmid = Column(String(20), nullable=False)
    sent_at = Column(DateTime, server_default=func.now())
    status = Column(String(50), default="sent")

class SearchHistory(Base):
    """
    Track user searches for personalized recommendations and history.
    """
    __tablename__ = "search_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    search_session_id = Column(String(50), unique=True, nullable=False, index=True)
    search_type = Column(String(20), nullable=False)  # "prompt" or "pmid"
    search_term = Column(Text, nullable=False)
    result_count = Column(Integer, default=0)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    
    # Relationships
    insight = relationship("SearchInsight", back_populates="search_record", uselist=False)

class ViewHistory(Base):
    """
    Track papers viewed by users for analytics and 'Recently Viewed' features.
    """
    __tablename__ = "view_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    pmid = Column(String(20), nullable=False, index=True)
    paper_title = Column(Text, nullable=True)
    viewed_at = Column(DateTime, server_default=func.now(), nullable=False)


class SearchInsight(Base):
    """
    Stores the AI Meta-Insight generated for a specific search session.
    """
    __tablename__ = "search_insights"

    id = Column(Integer, primary_key=True, autoincrement=True)
    search_history_id = Column(Integer, ForeignKey("search_history.id"), unique=True, nullable=False)
    query = Column(Text, nullable=False)
    insight_text = Column(LONGTEXT, nullable=False)
    paper_count = Column(Integer, default=0)
    created_at = Column(DateTime, server_default=func.now())

    search_record = relationship("SearchHistory", back_populates="insight")

