"""
Authentication service handling password hashing, user management, and token generation.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Optional

from fastapi import HTTPException, status
from jose import jwt, JWTError
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models import User, UserRole, Subscription, AlertPreference

from fastapi.concurrency import run_in_threadpool

settings = get_settings()

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class AuthService:
    """Service for handling authentication logic."""

    @staticmethod
    async def verify_password(plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash asynchronously."""
        return await run_in_threadpool(pwd_context.verify, plain_password, hashed_password)

    @staticmethod
    async def get_password_hash(password: str) -> str:
        """Generate password hash using bcrypt asynchronously."""
        return await run_in_threadpool(pwd_context.hash, password)

    @staticmethod
    def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
        """Create a new JWT access token."""
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(hours=settings.JWT_EXPIRATION_HOURS)
        
        to_encode.update({"exp": expire})
        
        encoded_jwt = jwt.encode(
            to_encode, 
            settings.JWT_SECRET, 
            algorithm=settings.JWT_ALGORITHM
        )
        return encoded_jwt

    @staticmethod
    async def get_user_by_email(session: AsyncSession, email: str) -> Optional[User]:
        """Retrieve a user by email."""
        result = await session.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    @staticmethod
    async def authenticate_user(
        session: AsyncSession, 
        email: str, 
        password: str
    ) -> Optional[User]:
        """Authenticate a user by email and password."""
        user = await AuthService.get_user_by_email(session, email)
        if not user:
            return None
        if not await AuthService.verify_password(password, user.hashed_password):
            return None
        return user

    @staticmethod
    async def create_user(
        session: AsyncSession, 
        email: str, 
        password: str, 
        full_name: Optional[str] = None
    ) -> User:
        """Create a new user with default settings."""
        # Check if user already exists
        existing_user = await AuthService.get_user_by_email(session, email)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered",
            )

        # Create user
        hashed_pwd = await AuthService.get_password_hash(password)
        new_user = User(
            email=email,
            hashed_password=hashed_pwd,
            full_name=full_name,
            role=UserRole.BASIC,
            is_active=True
        )
        session.add(new_user)
        # Flush to get the ID
        await session.flush()

        # Create default alert preference
        from app.models import AlertFrequency, SubscriptionStatus
        default_pref = AlertPreference(
            user_id=new_user.id,
            frequency=AlertFrequency.DAILY,
            therapeutic_areas=[],
            is_active=True
        )
        session.add(default_pref)
        
        # If this is the admin email (from config), make them premium
        if email == settings.PUBMED_EMAIL:
            new_user.role = UserRole.PREMIUM
            # Add subscription for admin
            subscription = Subscription(
                user_id=new_user.id,
                status=SubscriptionStatus.ACTIVE,
                expires_at=datetime.utcnow() + timedelta(days=365*10)  # 10 years
            )
            session.add(subscription)

        await session.commit()
        await session.refresh(new_user)
        return new_user
