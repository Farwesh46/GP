"""
Stakeholder mapping logic for medical domains and field-specific alerting.
"""
from __future__ import annotations
from typing import Dict, Optional
from app.config import STAKEHOLDER_DOMAINS

def get_stakeholder_type(query: str, title: str, abstract: str) -> str:
    """
    Determines the stakeholder medical field based on keywords in query or paper content.
    Returns a label like 'Heart specialist', 'Neurology', etc.
    """
    content = f"{query} {title} {abstract}".lower()
    
    # Priority check for specific domains
    for keyword, label in STAKEHOLDER_DOMAINS.items():
        if keyword in content:
            return label
            
    return "General Biomedical Research"

def get_alert_recipients(field: str) -> list[str]:
    """
    Mock function to simulate stakeholder email registration.
    In production, this would fetch from a 'users' or 'stakeholders' table.
    """
    # For demonstration, we use the sender/receiver email if it matches or a default.
    from app.config import get_settings
    settings = get_settings()
    
    # Returning the user's provided MAIL_FROM or another provided email for demo
    return [settings.MAIL_FROM] # For the purpose of this bot, we alert the user
