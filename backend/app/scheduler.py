"""
Scheduler module using APScheduler to run background tasks.
"""
import asyncio
from typing import Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from app.config import get_settings
from app.services.pipeline_service import PipelineService

settings = get_settings()

scheduler: Optional[AsyncIOScheduler] = None

def start_scheduler():
    """Start the global scheduler."""
    global scheduler
    
    if not settings.SCHEDULER_ENABLED:
        print("Scheduler disabled in configuration.")
        return

    if scheduler:
        return 

    scheduler = AsyncIOScheduler()
    
    # Add Morning Job (9:00 AM IST)
    scheduler.add_job(
        PipelineService.run_pipeline,
        CronTrigger(
            hour=9,
            minute=0,
            timezone=settings.ALERT_TIMEZONE
        ),
        id="morning_pipeline",
        replace_existing=True,
    )

    # Add Evening Job (7:15 PM IST)
    scheduler.add_job(
        PipelineService.run_pipeline,
        CronTrigger(
            hour=19,
            minute=15,
            timezone=settings.ALERT_TIMEZONE
        ),
        id="evening_pipeline",
        replace_existing=True,
    )
    
    scheduler.start()
    print(f"Scheduler started with dual runs (09:00 & 19:15) in {settings.ALERT_TIMEZONE}")


def shutdown_scheduler():
    """Shutdown the scheduler gracefully."""
    global scheduler
    if scheduler:
        scheduler.shutdown()
        print("Scheduler shut down.")
