import asyncio
from sqlalchemy import select
from app.db import AsyncSessionLocal
from app.models import User
from dotenv import load_dotenv

load_dotenv()

async def list_users():
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User))
        users = result.scalars().all()
        for u in users:
            print(f"{u.id}: {u.email} ({u.role})")

if __name__ == "__main__":
    asyncio.run(list_users())
