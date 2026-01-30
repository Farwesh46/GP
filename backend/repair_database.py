import asyncio
import os
from sqlalchemy import text
from app.db import engine, AsyncSessionLocal
from dotenv import load_dotenv

load_dotenv()

async def repair_schema():
    print("Starting Database Schema Repair...")
    
    async with engine.connect() as conn:
        # 1. Check 'summaries' table for 'why_it_matters'
        print("Checking 'summaries' table...")
        try:
            # Check if column exists
            result = await conn.execute(text("SHOW COLUMNS FROM summaries LIKE 'why_it_matters'"))
            if not result.fetchone():
                print("Adding 'why_it_matters' column to 'summaries' table...")
                await conn.execute(text("ALTER TABLE summaries ADD COLUMN why_it_matters TEXT"))
                print("Successfully added 'why_it_matters'.")
            else:
                print("'why_it_matters' column already exists.")
        except Exception as e:
            print(f"Error checking 'summaries': {e}")

        # 2. Check 'papers' table for missing columns
        print("Checking 'papers' table for new columns...")
        paper_columns = {
            "ai_summary": "LONGTEXT",
            "ai_insight": "LONGTEXT",
            "confidence": "FLOAT",
            "is_relevant": "BOOLEAN"
        }
        
        for col_name, col_type in paper_columns.items():
            try:
                result = await conn.execute(text(f"SHOW COLUMNS FROM papers LIKE '{col_name}'"))
                if not result.fetchone():
                    print(f"Adding '{col_name}' column to 'papers' table...")
                    await conn.execute(text(f"ALTER TABLE papers ADD COLUMN {col_name} {col_type}"))
                    print(f"Successfully added '{col_name}'.")
                else:
                    print(f"'{col_name}' column already exists.")
            except Exception as e:
                print(f"Error checking/adding '{col_name}': {e}")

        await conn.commit()
    
    print("Database Schema Repair Complete!")

if __name__ == "__main__":
    asyncio.run(repair_schema())
