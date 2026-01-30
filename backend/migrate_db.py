"""
Database migration script to add missing columns to papers table.
Run this to fix schema mismatches.
"""
import asyncio
from sqlalchemy import text
from app.db import engine


async def migrate_papers_table():
    """Add missing columns to papers table."""
    async with engine.begin() as conn:
        # Check and add missing columns
        columns_to_add = [
            "ADD COLUMN IF NOT EXISTS relevance_rating VARCHAR(50)",
            "ADD COLUMN IF NOT EXISTS confidence_score FLOAT",
            "ADD COLUMN IF NOT EXISTS matching_rate FLOAT",
            "ADD COLUMN IF NOT EXISTS why_it_matters TEXT",
            "ADD COLUMN IF NOT EXISTS clinical_significance TEXT",
            "ADD COLUMN IF NOT EXISTS research_impact TEXT",
            "ADD COLUMN IF NOT EXISTS confidence FLOAT"
        ]
        
        for col_def in columns_to_add:
            try:
                await conn.execute(text(f"ALTER TABLE papers {col_def}"))
                print(f"✓ Added column: {col_def}")
            except Exception as e:
                if "Duplicate column" in str(e):
                    print(f"- Column already exists: {col_def}")
                else:
                    print(f"✗ Error adding column: {e}")
        
        print("\n✅ Migration complete!")


if __name__ == "__main__":
    asyncio.run(migrate_papers_table())
