import asyncio
import json
from sqlalchemy import select, update
from app.db import AsyncSessionLocal
from app.models import AlertPreference
from dotenv import load_dotenv

load_dotenv()

async def migrate_prefs():
    print("Migrating stale therapeutic area labels to new IDs...")
    mapping = {
        "Heart": "cardiology",
        "Brain": "neurology",
        "Cancer": "oncology",
        "Lungs": "pulmonology",
        "Infections": "infectious"
    }
    
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(AlertPreference))
        prefs = result.scalars().all()
        
        count = 0
        for p in prefs:
            if not p.therapeutic_areas:
                continue
            
            new_areas = []
            changed = False
            for area in p.therapeutic_areas:
                if area in mapping:
                    new_areas.append(mapping[area])
                    changed = True
                else:
                    new_areas.append(area)
            
            if changed:
                p.therapeutic_areas = new_areas
                count += 1
        
        if count > 0:
            await session.commit()
            print(f"Successfully migrated {count} user preference records.")
        else:
            print("No stale records found to migrate.")

if __name__ == "__main__":
    asyncio.run(migrate_prefs())
