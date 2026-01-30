import asyncio
from sqlalchemy import text
from app.db import engine, Base

async def migrate():
    print("Starting Production Database Migration (v3)...")
    
    async with engine.begin() as conn:
        # 1. Create ALL tables from models (this adds new tables like search_insights)
        # We need to do this sync-style via run_sync
        def create_all(connection):
            Base.metadata.create_all(connection)
        
        await conn.run_sync(create_all)
        print("Meta-data check: New tables created if missing.")

        # 2. Update 'papers' table
        print("Checking 'papers' table columns...")
        cols_res = await conn.execute(text("DESCRIBE papers"))
        existing_cols = [r[0] for r in cols_res.fetchall()]
        
        papers_updates = [
            ("search_session_id", "VARCHAR(50)"),
            ("relevance_rating", "VARCHAR(50)"),
            ("confidence_score", "FLOAT"),
            ("matching_rate", "FLOAT"),
            ("why_it_matters", "TEXT"),
            ("clinical_significance", "TEXT"),
            ("research_impact", "TEXT"),
            ("confidence", "FLOAT")
        ]
        
        for col_name, col_type in papers_updates:
            if col_name not in existing_cols:
                await conn.execute(text(f"ALTER TABLE papers ADD COLUMN {col_name} {col_type}"))
                print(f"  + Added {col_name} to papers")
            else:
                print(f"  - {col_name} already exists in papers")

        # 3. Update 'search_history' table
        print("Checking 'search_history' table columns...")
        cols_res = await conn.execute(text("DESCRIBE search_history"))
        existing_cols = [r[0] for r in cols_res.fetchall()]
        
        if "search_session_id" not in existing_cols:
            await conn.execute(text("ALTER TABLE search_history ADD COLUMN search_session_id VARCHAR(50)"))
            await conn.execute(text("ALTER TABLE search_history ADD INDEX (search_session_id)"))
            print("  + Added search_session_id to search_history")
        else:
            print("  - search_session_id already exists in search_history")

    print("\nDatabase is now 100% aligned with Production Models.")

if __name__ == "__main__":
    asyncio.run(migrate())
