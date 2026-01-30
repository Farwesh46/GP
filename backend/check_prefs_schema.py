import asyncio
from sqlalchemy import text
from app.db import engine
from dotenv import load_dotenv

load_dotenv()

async def check_prefs():
    print("Checking 'alert_preferences' table...")
    async with engine.connect() as conn:
        try:
            result = await conn.execute(text("DESCRIBE alert_preferences"))
            columns = result.fetchall()
            for col in columns:
                print(col)
        except Exception as e:
            print(f"Error describing 'alert_preferences': {e}")

if __name__ == "__main__":
    asyncio.run(check_prefs())
