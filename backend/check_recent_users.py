import asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text

async def check_users():
    engine = create_async_engine('mysql+aiomysql://root:admin@localhost:3306/pubmed_monitor')
    try:
        async with engine.connect() as conn:
            print("DB Connected")
            result = await conn.execute(text("SELECT email, role, created_at FROM users ORDER BY created_at DESC LIMIT 10"))
            print("Recent Users:")
            for row in result.fetchall():
                print(f"  Email: {row[0]}, Role: {row[1]}, Created: {row[2]}")
                
    except Exception as e:
        print(f"DB Error: {e}")

if __name__ == "__main__":
    asyncio.run(check_users())
