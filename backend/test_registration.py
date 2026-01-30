import asyncio
import sys
import os

# Add project root to sys.path
sys.path.append(os.getcwd())

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from app.models import User, UserRole, AlertPreference, AlertFrequency
from app.services.auth_service import pwd_context

async def test_creation():
    engine = create_async_engine('mysql+aiomysql://root:admin@localhost:3306/pubmed_monitor')
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session() as session:
        print("Testing User creation...")
        test_email = f"test_{os.urandom(4).hex()}@example.com"
        new_user = User(
            email=test_email,
            hashed_password=pwd_context.hash("testpassword123"),
            full_name="Test User",
            role=UserRole.BASIC,
            is_active=True
        )
        session.add(new_user)
        try:
            await session.flush()
            print(f"User flushed with ID: {new_user.id}")
            
            pref = AlertPreference(
                user_id=new_user.id,
                frequency=AlertFrequency.DAILY,
                therapeutic_areas=[]
            )
            session.add(pref)
            await session.commit()
            print("Successfully committed user and preferences!")
            
            # Clean up
            await session.delete(pref)
            await session.delete(new_user)
            await session.commit()
            print("Cleanup successful.")
            
        except Exception as e:
            print(f"Error during creation: {e}")
            await session.rollback()

if __name__ == "__main__":
    asyncio.run(test_creation())
