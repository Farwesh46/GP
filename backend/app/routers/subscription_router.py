"""
Router for managing user subscriptions.
"""
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_user
from app.db import get_db
from app.models import User, UserRole, Subscription, SubscriptionStatus

router = APIRouter(prefix="/subscriptions", tags=["Subscriptions"])


# -----------------------------------------------------------------------------
# Pydantic Schemas
# -----------------------------------------------------------------------------

class SubscriptionResponse(BaseModel):
    """Schema for subscription status."""
    status: str
    started_at: datetime
    expires_at: Optional[datetime]
    is_valid: bool

    class Config:
        from_attributes = True


# -----------------------------------------------------------------------------
# Endpoints
# -----------------------------------------------------------------------------

@router.get("/me", response_model=SubscriptionResponse)
async def get_my_subscription(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    """Get current user's subscription status."""
    result = await session.execute(
        select(Subscription).where(Subscription.user_id == current_user.id)
    )
    sub = result.scalar_one_or_none()
    
    if not sub:
        # No subscription record means they are effectively on a free tier 
        # (or just have no premium record)
        return {
            "status": "expired", 
            "started_at": datetime.utcnow(), 
            "expires_at": None,
            "is_valid": False
        }
    
    return sub


@router.post("/upgrade")
async def upgrade_to_premium(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Simulate upgrading to premium.
    In a real app, this would involve Payment Gateway integration (Stripe/Razorpay).
    """
    if current_user.role == UserRole.PREMIUM:
        return {"message": "Already premium"}
        
    # check if subscription record exists
    result = await session.execute(
        select(Subscription).where(Subscription.user_id == current_user.id)
    )
    sub = result.scalar_one_or_none()
    
    if not sub:
        sub = Subscription(user_id=current_user.id)
        session.add(sub)
        
    # Update subscription
    sub.status = SubscriptionStatus.ACTIVE
    sub.started_at = datetime.utcnow()
    sub.expires_at = datetime.utcnow() + timedelta(days=30) # 1 month trial
    
    # Update user role
    current_user.role = UserRole.PREMIUM
    
    await session.commit()
    return {"message": "Upgraded to Premium successfully"}


@router.post("/cancel")
async def cancel_subscription(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    """Cancel premium subscription."""
    if current_user.role != UserRole.PREMIUM:
        return {"message": "Not a premium user"}

    result = await session.execute(
        select(Subscription).where(Subscription.user_id == current_user.id)
    )
    sub = result.scalar_one_or_none()
    
    if sub:
        sub.status = SubscriptionStatus.CANCELLED
        sub.cancelled_at = datetime.utcnow()
        
    # Downgrade user role immediately (or keep until period ends in real app)
    # For simplicity, we downgrade immediately
    current_user.role = UserRole.BASIC
    
    await session.commit()
    return {"message": "Subscription cancelled"}
