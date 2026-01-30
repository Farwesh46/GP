import asyncio
from sqlalchemy import select
from app.db import AsyncSessionLocal
from app.models import User, AlertPreference
from dotenv import load_dotenv

load_dotenv()

async def check_user_prefs(email: str):
    print(f"Checking preferences for user: {email}")
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        if not user:
            print("User not found.")
            return
        
        result = await session.execute(select(AlertPreference).where(AlertPreference.user_id == user.id))
        pref = result.scalar_one_or_none()
        if not pref:
            print("No preferences found for this user.")
            return
        
        print(f"ID: {pref.id}")
        print(f"User ID: {pref.user_id}")
        print(f"Is Active: {pref.is_active}")
        print(f"Frequency: {pref.frequency}")
        print(f"Therapeutic Areas: {pref.therapeutic_areas}")

if __name__ == "__main__":
    import sys
    email = sys.argv[1] if len(sys.argv) > 1 else "knfarwesh2503@gmail.com"
    asyncio.run(check_user_prefs(email))
