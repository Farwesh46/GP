import asyncio
from sqlalchemy import text
from app.db import engine
from dotenv import load_dotenv

load_dotenv()

async def update_enum():
    print("Updating 'frequency' enum in 'alert_preferences'...")
    async with engine.connect() as conn:
        try:
            # Add INSTANT to the enum
            await conn.execute(text("ALTER TABLE alert_preferences MODIFY COLUMN frequency ENUM('DAILY','WEEKLY','MONTHLY','YEARLY','INSTANT') NOT NULL"))
            await conn.commit()
            print("Successfully updated frequency enum.")
        except Exception as e:
            print(f"Error updating enum: {e}")

if __name__ == "__main__":
    asyncio.run(update_enum())
