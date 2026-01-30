import asyncio
from sqlalchemy import select, delete
from app.db import AsyncSessionLocal
from app.models import User, AlertPreference, Subscription, NotificationHistory, SearchHistory
from dotenv import load_dotenv

load_dotenv()

async def delete_user(email: str):
    print(f"Attempting to delete user: {email}")
    async with AsyncSessionLocal() as session:
        # Find user
        result = await session.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        
        if not user:
            print(f"User {email} not found in database.")
            return

        user_id = user.id
        print(f"User ID identified: {user_id}. Proceeding with cleanup...")

        # 1. Delete Preferences
        await session.execute(delete(AlertPreference).where(AlertPreference.user_id == user_id))
        
        # 2. Delete Subscriptions
        await session.execute(delete(Subscription).where(Subscription.user_id == user_id))
        
        # 3. Delete Notification History
        await session.execute(delete(NotificationHistory).where(NotificationHistory.user_id == user_id))
        
        # 4. Delete Search History
        await session.execute(delete(SearchHistory).where(SearchHistory.user_id == user_id))
        
        # 5. Finally, delete the User
        await session.execute(delete(User).where(User.id == user_id))
        
        await session.commit()
        print(f"✅ User {email} and all related data have been successfully removed.")
        print("They can now register as a fresh user.")

if __name__ == "__main__":
    import sys
    target_email = "knfarwesh2004@gmail.com"
    asyncio.run(delete_user(target_email))
