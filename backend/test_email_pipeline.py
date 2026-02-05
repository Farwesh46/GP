
import asyncio
from app.routers.preferences_router import run_real_time_research_pipeline
from dotenv import load_dotenv
import os

load_dotenv()

async def manual_trigger():
    user_id = 41
    user_email = "knfarwesh2503@gmail.com"
    area_ids = ["cardiology", "Liver"]
    
    print(f"--- MANUAL TRIGGER FOR {user_email} ---")
    await run_real_time_research_pipeline(user_id, user_email, area_ids)
    print("--- TRIGGER COMPLETE ---")

if __name__ == "__main__":
    asyncio.run(manual_trigger())
