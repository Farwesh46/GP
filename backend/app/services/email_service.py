"""
Service for sending email notifications via SMTP.
"""
from typing import List, Dict, Any
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

import aiosmtplib
from jinja2 import Environment, FileSystemLoader

from app.config import get_settings

settings = get_settings()

# Jinja2 environment for templates
template_loader = FileSystemLoader(searchpath="./app/templates")
template_env = Environment(loader=template_loader)


class EmailService:
    """Service for handling email operations."""

    @staticmethod
    async def send_email(
        to_email: str, 
        subject: str, 
        html_content: str
    ):
        """Send an email using configured SMTP server."""
        if not settings.MAIL_SERVER or not settings.MAIL_USERNAME:
            print(f"SMTP not configured. Skipping email to {to_email}")
            print(f"Subject: {subject}")
            return

        message = MIMEMultipart("alternative")
        message["From"] = settings.MAIL_FROM
        message["To"] = to_email
        message["Subject"] = subject

        message.attach(MIMEText(html_content, "html"))

        # Implicit TLS (SSL) is only for port 465. 
        # Port 587 and others use STARTTLS which is handled by aiosmtplib when use_tls=False
        is_ssl = (settings.MAIL_PORT == 465)

        try:
            async with aiosmtplib.SMTP(
                hostname=settings.MAIL_SERVER, 
                port=settings.MAIL_PORT,
                use_tls=is_ssl
            ) as smtp:
                await smtp.login(settings.MAIL_USERNAME, settings.MAIL_PASSWORD)
                await smtp.send_message(message)
                
            print(f"Email sent to {to_email}")
        except Exception as e:
            print(f"Failed to send email to {to_email}: {e}")
            raise e

    @staticmethod
    async def send_research_alert(
        user_email: str, 
        papers: List[Dict[str, Any]],
        therapeutic_areas: List[str]
    ):
        """
        Send the professional BioNova AI research intelligence update.
        Cleaned up plain-text version without Markdown symbols.
        """
        if not papers:
            return

        subject = "New Clinical Research Papers Matching Your Therapeutic Interests"
        
        # Resolve domains for display
        domain_display = " / ".join(therapeutic_areas) if therapeutic_areas else "Selected Medical Domains"

        # Build Body
        body = "Dear Stakeholder,\n\n"
        body += "This is your scheduled research intelligence update from BioNova AI – Scientific Literature Monitoring Platform.\n\n"
        body += "Our system continuously monitors newly published PubMed literature and identifies studies aligned with your selected therapeutic domains, prioritizing clinical relevance, evidence strength, and recency.\n\n"
        body += "Below are the top research publications (up to 10) relevant to your focus areas.\n\n"
        body += "--------------------------------------------------------------------------------\n"
        body += "TOP RESEARCH MATCHES\n"
        body += "--------------------------------------------------------------------------------\n\n"
        
        for idx, paper in enumerate(papers[:10], 1):
            title = paper.get('title', 'Unknown Title')
            date = paper.get('pub_date', 'Recent')
            pmid = paper.get('pmid', 'N/A')
            insight = paper.get('ai_summary') or "Summary currently unavailable."
            
            # Simple study type detection
            title_lower = title.lower()
            study_type = "Research Study"
            if "randomized" in title_lower or "clinical trial" in title_lower:
                study_type = "Clinical Trial"
            elif "meta-analysis" in title_lower:
                study_type = "Meta-analysis"
            elif "systematic review" in title_lower or "review" in title_lower:
                study_type = "Review"
            elif "observational" in title_lower:
                study_type = "Observational Study"

            body += f"{idx}. Title: {title}\n"
            body += f"Therapeutic Area: {domain_display}\n"
            body += f"Publication Date: {date}\n"
            body += f"Study Type: {study_type}\n"
            body += f"Clinical Insight: {insight}\n"
            body += f"PubMed ID: {pmid}\n"
            body += f"Official Link: https://pubmed.ncbi.nlm.nih.gov/{pmid}/\n\n"
            body += "--------------------------------------------------------------------------------\n\n"
            
        body += "SELECTION CRITERIA\n\n"
        body += "These publications were prioritized based on:\n\n"
        body += "- Match with your selected therapeutic domains\n"
        body += "- Recency of publication\n"
        body += "- Clinical and scientific relevance scoring\n"
        body += "- Evidence strength signals\n\n"
        body += "You can modify alert frequency or therapeutic preferences anytime from your BioNova AI account settings.\n\n"
        body += "Stay informed. Stay evidence-driven.\n\n"
        body += "BioNova AI\n"
        body += "Scientific Literature Intelligence Platform\n"
        body += "Powered by Agilisium Consulting\n\n"
        body += "--------------------------------------------------------------------------------\n"
        body += "This is an automated research intelligence notification."
        
        await EmailService.send_email_text(user_email, subject, body)

    @staticmethod
    async def send_email_text(
        to_email: str, 
        subject: str, 
        text_content: str
    ):
        """Send a plain text email."""
        if not settings.MAIL_SERVER or not settings.MAIL_USERNAME:
            print(f"SMTP not configured. Skipping email to {to_email}")
            print(f"Subject: {subject}")
            print(f"Body: {text_content[:100]}...")
            return

        message = MIMEMultipart("alternative")
        message["From"] = settings.MAIL_FROM
        message["To"] = to_email
        message["Subject"] = subject

        message.attach(MIMEText(text_content, "plain"))

        is_ssl = (settings.MAIL_PORT == 465)

        try:
            async with aiosmtplib.SMTP(
                hostname=settings.MAIL_SERVER, 
                port=settings.MAIL_PORT,
                use_tls=is_ssl
            ) as smtp:
                await smtp.login(settings.MAIL_USERNAME, settings.MAIL_PASSWORD)
                await smtp.send_message(message)
                
            print(f"Email sent to {to_email}")
        except Exception as e:
            print(f"Failed to send email to {to_email}: {e}")
            raise e
