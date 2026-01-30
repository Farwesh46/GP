"""
Configuration module for the AI Scientific Literature Monitoring & Alert System.
"""
from __future__ import annotations
import os
from functools import lru_cache
from dotenv import load_dotenv

# Load .env file
load_dotenv()

class Settings:
    """Application settings loaded from environment variables."""
    
    # Database
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", 
        "mysql+aiomysql://root:admin@localhost:3306/pubmed_monitor"
    )
    
    # JWT Authentication
    JWT_SECRET: str = os.getenv("JWT_SECRET", "FHdK2sb0m6h08QGpZ3Ov2hIyWV5RW_K9ynFHVR4DYek")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    JWT_EXPIRATION_HOURS: int = int(os.getenv("JWT_EXPIRATION_HOURS", "24"))
    
    # Ollama LLM
    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    OLLAMA_TIMEOUT: int = int(os.getenv("OLLAMA_TIMEOUT", "300"))
    OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "llama3.1:8b")
    
    # SMTP Email (Yahoo Mail configured)
    MAIL_SERVER: str = os.getenv("MAIL_SERVER", "smtp.mail.yahoo.com")
    MAIL_PORT: int = int(os.getenv("MAIL_PORT", "587"))
    MAIL_USERNAME: str = os.getenv("MAIL_USERNAME", "")
    MAIL_PASSWORD: str = os.getenv("MAIL_PASSWORD", "")
    MAIL_FROM: str = os.getenv("MAIL_FROM", "")
    MAIL_ENCRYPTION: str = os.getenv("MAIL_ENCRYPTION", "tls")
    
    # PubMed
    PUBMED_EMAIL: str = os.getenv("PUBMED_EMAIL", "knfarwesh2004@yahoo.com")
    
    # Application
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"

@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()

# Stakeholder Domain Mapping
STAKEHOLDER_DOMAINS = {
    "oncology": "Oncology",
    "cardiology": "Cardiology",
    "neurology": "Neurology",
    "immunology": "Immunology",
    "infectious": "Infectious Diseases",
    "pulmonology": "Pulmonology",
    "gastroenterology": "Gastroenterology",
    "endocrinology": "Endocrinology",
    "rare_diseases": "Rare Diseases",
    "clinical_trials": "Clinical Trials",
    "drug_discovery": "Drug Discovery",
    "genomics": "Genomics/Precision Medicine"
}

# Therapeutic Areas for Preferences
THERAPEUTIC_AREAS = [
    {"id": "oncology", "name": "Oncology / Cancer", "keywords": ["cancer", "oncology", "tumor", "carcinoma"]},
    {"id": "cardiology", "name": "Cardiology", "keywords": ["cardiology", "heart", "cardiac", "cardiovascular"]},
    {"id": "neurology", "name": "Neurology", "keywords": ["neurology", "brain", "neurological", "neural"]},
    {"id": "immunology", "name": "Immunology", "keywords": ["immunology", "immune", "antibody", "immunotherapy"]},
    {"id": "infectious", "name": "Infectious Diseases", "keywords": ["infectious", "infection", "pathogen", "antimicrobial"]},
    {"id": "pulmonology", "name": "Respiratory / Pulmonology", "keywords": ["pulmonology", "respiratory", "lung", "pulmonary"]},
    {"id": "gastroenterology", "name": "Gastroenterology", "keywords": ["gastroenterology", "digestive", "gastrointestinal", "GI"]},
    {"id": "endocrinology", "name": "Endocrinology", "keywords": ["endocrinology", "hormone", "diabetes", "metabolic"]},
    {"id": "rare_diseases", "name": "Rare Diseases", "keywords": ["rare disease", "orphan drug", "genetic disorder"]},
    {"id": "clinical_trials", "name": "Clinical Trials", "keywords": ["clinical trial", "randomized", "phase", "RCT"]},
    {"id": "drug_discovery", "name": "Drug Discovery", "keywords": ["drug discovery", "pharmaceutical", "therapeutic", "compound"]},
    {"id": "genomics", "name": "Genomics / Precision Medicine", "keywords": ["genomics", "precision medicine", "personalized", "genetic"]}
]

ALERT_FREQUENCIES = [
    {"id": "INSTANT", "name": "Instant", "days": 0},
    {"id": "DAILY", "name": "Daily", "days": 1},
    {"id": "WEEKLY", "name": "Weekly", "days": 7}
]
