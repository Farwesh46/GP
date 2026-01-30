"""
Database seeding script for VIP Stakeholders.
Creates premium users and assigns their therapeutic areas.
"""
import asyncio
import sys
import os

# Add parent directory to path to allow imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db import AsyncSessionLocal, init_db
from app.models import User, UserRole, AlertPreference, AlertFrequency, Subscription, SubscriptionStatus
from app.services.auth_service import AuthService
from sqlalchemy import select

STAKEHOLDERS = [
    {
        "email": "ashokkumar.mohan@agilisium.com",
        "full_name": "Ashokkumar Mohan",
        "areas": ["Brain", "Lung"],
        "role": UserRole.PREMIUM
    },
    {
        "email": "anandajothi.babu@agilisium.com",
        "full_name": "Anandajothi Babu",
        "areas": ["Heart", "Eyes", "Ears"],
        "role": UserRole.PREMIUM
    },
    {
        "email": "knfarwesh2004@gmail.com",
        "full_name": "Farwesh K N",
        "areas": ["Life Sciences", "Oncology", "Neurology"],
        "role": UserRole.PREMIUM
    },
    {
        "email": "vinodkumar.chandrasekar@agilisium.com",
        "full_name": "Vinod Kumar Chandrasekar",
        "areas": ["Drug", "Cancer"],
        "role": UserRole.PREMIUM
    },
    {
        "email": "naveenkumar.govindaraj@agilisium.com",
        "full_name": "Naveen Kumar Govindaraj",
        "areas": ["Drug", "Clinical Trials", "Virus"],
        "role": UserRole.PREMIUM
    }
]

DEFAULT_PASSWORD = "Password123!"

async def seed_stakeholders():
    print("Starting Stakeholder Seeding...")
    # Ensure tables exist
    await init_db()
    
    async with AsyncSessionLocal() as session:
        for sh in STAKEHOLDERS:
            # Check if user exists
            result = await session.execute(select(User).where(User.email == sh["email"]))
            user = result.scalar_one_or_none()
            
            if user:
                print(f"User {sh['email']} already exists. Updating role/prefs...")
                user.role = sh["role"]
                user.full_name = sh["full_name"]
            else:
                print(f"Creating user {sh['email']}...")
                user = await AuthService.create_user(
                    session=session,
                    email=sh["email"],
                    password=DEFAULT_PASSWORD,
                    full_name=sh["full_name"]
                )
                user.role = sh["role"]
            
            # Ensure premium subscription exists for them
            sub_res = await session.execute(select(Subscription).where(Subscription.user_id == user.id))
            sub = sub_res.scalar_one_or_none()
            if not sub:
                sub = Subscription(user_id=user.id, status=SubscriptionStatus.ACTIVE)
                session.add(sub)
            else:
                sub.status = SubscriptionStatus.ACTIVE
            
            # Set specific therapeutic areas
            pref_res = await session.execute(select(AlertPreference).where(AlertPreference.user_id == user.id))
            pref = pref_res.scalar_one_or_none()
            if pref:
                pref.therapeutic_areas = sh["areas"]
                pref.frequency = AlertFrequency.DAILY
                pref.is_active = True
            
            await session.commit()
            print(f"Successfully configured {sh['full_name']} ({sh['email']})")

    print("\nSeeding complete!")
    print(f"Note: All new users have the default password: {DEFAULT_PASSWORD}")

if __name__ == "__main__":
    asyncio.run(seed_stakeholders())
