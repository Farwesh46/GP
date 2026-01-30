"""
Email delivery service for professional scientific research alerts via Yahoo SMTP.
"""
from __future__ import annotations
import aiosmtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.config import get_settings

settings = get_settings()

async def send_research_alert(
    to_email: str,
    stakeholder_field: str,
    paper_data: dict
):
    """
    Sends a professional HTML email alert for a newly discovered research paper.
    """
    # Create the email message
    message = MIMEMultipart("alternative")
    message["Subject"] = f"🔬 Research Alert: New Breakthrough in {stakeholder_field}"
    message["From"] = settings.MAIL_FROM
    message["To"] = to_email

    # HTML Template
    html = f"""
    <html>
      <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; background-color: #f4f7f6; padding: 20px;">
        <div style="max-width: 650px; margin: 0 auto; background-color: #ffffff; border: 1px solid #e0e0e0; padding: 30px; border-radius: 12px; box-shadow: 0 4px 6px rgba(0,0,0,0.05);">
          <div style="text-align: center; margin-bottom: 25px;">
            <h1 style="color: #1e3a8a; margin: 0; font-size: 28px;">BioNova AI</h1>
            <p style="color: #64748b; font-size: 14px; margin-top: 5px;">Scientific Literature Monitoring Pipeline</p>
            <p style="color: #2563eb; font-weight: bold; font-size: 12px; margin-top: 5px; text-transform: uppercase; letter-spacing: 1px;">
              Powered by Agilisium Consulting
            </p>
          </div>

          <div style="background-color: #eff6ff; border-left: 4px solid #2563eb; padding: 15px; margin-bottom: 25px; border-radius: 4px;">
            <p style="margin: 0; color: #1e40af;"><strong>New Research Alert:</strong> {stakeholder_field}</p>
          </div>
          
          <h3 style="color: #1e3a8a; border-bottom: 2px solid #eff6ff; padding-bottom: 8px; margin-top: 0;">🧬 Paper Details</h3>
          <p style="margin: 8px 0;"><strong>Title:</strong> {paper_data.get('title')}</p>
          <p style="margin: 8px 0;"><strong>Journal:</strong> {paper_data.get('journal')}</p>
          <p style="margin: 8px 0;"><strong>Publication Date:</strong> {paper_data.get('pub_date')}</p>
          <p style="margin: 8px 0;"><strong>PMID:</strong> {paper_data.get('pmid')}</p>
          <p style="margin: 15px 0;"> <a href="{paper_data.get('url')}" style="background-color: #2563eb; color: white; padding: 10px 20px; text-decoration: none; border-radius: 6px; font-weight: bold; display: inline-block;">View on PubMed</a></p>
          
          <div style="margin: 25px 0; border: 1px solid #e2e8f0; border-radius: 8px; overflow: hidden;">
            <div style="background-color: #f8fafc; padding: 12px; border-bottom: 1px solid #e2e8f0;">
              <h4 style="margin: 0; color: #475569;">🤖 AI-Generated Analysis</h4>
            </div>
            <div style="padding: 20px;">
              <p style="margin-top: 0;"><strong>Summary:</strong><br/>{paper_data.get('ai_summary')}</p>
              
              <div style="margin-top: 15px; display: grid; gap: 15px;">
                <div style="background-color: #f1f5f9; padding: 12px; border-radius: 6px;">
                  <strong style="color: #1e40af;">💡 Why This Paper Matters:</strong><br/>
                  <span style="font-size: 14px;">{paper_data.get('why_it_matters')}</span>
                </div>
                
                <div style="background-color: #f0fdf4; padding: 12px; border-radius: 6px;">
                  <strong style="color: #166534;">🏥 Clinical Significance:</strong><br/>
                  <span style="font-size: 14px;">{paper_data.get('clinical_significance')}</span>
                </div>
                
                <div style="background-color: #fef2f2; padding: 12px; border-radius: 6px;">
                  <strong style="color: #991b1b;">🔬 Research Impact:</strong><br/>
                  <span style="font-size: 14px;">{paper_data.get('research_impact')}</span>
                </div>
              </div>
            </div>
          </div>
          
          <div style="text-align: center; margin-top: 30px; padding-top: 20px; border-top: 1px solid #e2e8f0; color: #94a3b8; font-size: 12px;">
            <p style="margin-bottom: 5px;">&copy; 2026 BioNova AI — All Rights Reserved.</p>
            <p style="margin: 0; font-weight: bold;">Agilisium Consulting Portfolio Project</p>
          </div>
        </div>
      </body>
    </html>
    """
    
    message.attach(MIMEText(html, "html"))

    try:
        await aiosmtplib.send(
            message,
            hostname=settings.MAIL_SERVER,
            port=settings.MAIL_PORT,
            username=settings.MAIL_USERNAME,
            password=settings.MAIL_PASSWORD,
            use_tls=(settings.MAIL_ENCRYPTION == "tls")
        )
        print(f"Email alert sent successfully to {to_email}")
    except Exception as e:
        print(f"Failed to send email alert: {e}")
