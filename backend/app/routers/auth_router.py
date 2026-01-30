"""
Authentication router handling login, signup, and user info endpoints.
"""
import enum
from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.auth import get_current_user
from app.models import User, UserRole
from app.services.auth_service import AuthService
from app.config import get_settings

router = APIRouter(prefix="/auth", tags=["Authentication"])
settings = get_settings()


# -----------------------------------------------------------------------------
# Pydantic Schemas
# -----------------------------------------------------------------------------

class UserCreate(BaseModel):
    """Schema for user registration."""
    email: EmailStr
    password: str = Field(..., min_length=8)
    full_name: Optional[str] = None


class UserLogin(BaseModel):
    """Schema for user login."""
    email: EmailStr
    password: str


class Token(BaseModel):
    """Schema for JWT token response."""
    access_token: str
    token_type: str
    user_id: int
    email: str
    role: str


class UserResponse(BaseModel):
    """Schema for user profile response."""
    id: int
    email: str
    full_name: Optional[str]
    role: str
    is_active: bool

    class Config:
        from_attributes = True
        json_encoders = {
            enum.Enum: lambda v: v.value
        }


# -----------------------------------------------------------------------------
# Endpoints
# -----------------------------------------------------------------------------

@router.post("/signup", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def signup(
    user_data: UserCreate, 
    session: AsyncSession = Depends(get_db)
):
    print(f"DEBUG: Signup logic - email={user_data.email}")
    try:
        user = await AuthService.create_user(
            session=session,
            email=user_data.email,
            password=user_data.password,
            full_name=user_data.full_name,
        )
        print(f"DEBUG: Signup created user: {user.id} ({user.email})")
        
        # Explicit conversion to ensure Pydantic doesn't fail
        role_str = str(user.role.value) if hasattr(user.role, "value") else str(user.role)
        
        return UserResponse(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            role=role_str,
            is_active=bool(user.is_active)
        )
    except HTTPException:
        # Re-raise FastAPIs own errors
        raise
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        print(f"DEBUG: Signup EXCEPTION: {error_trace}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Signup failing: {str(e)}"
        )


@router.post("/login", response_model=Token)
async def login(
    user_data: UserLogin, 
    session: AsyncSession = Depends(get_db)
):
    """Authenticate user and return JWT token."""
    print(f"DEBUG: Login attempt for email: {user_data.email}")
    try:
        user = await AuthService.authenticate_user(
            session=session,
            email=user_data.email,
            password=user_data.password
        )
        if not user:
            print(f"DEBUG: Login failed - Invalid credentials for {user_data.email}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        print(f"DEBUG: Login successful for {user_data.email}, role: {user.role}")
        
        access_token = AuthService.create_access_token(
            data={"sub": str(user.id), "role": user.role.value if hasattr(user.role, "value") else str(user.role), "email": user.email}
        )
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user_id": user.id,
            "email": user.email,
            "role": user.role.value if hasattr(user.role, "value") else str(user.role)
        }
    except Exception as e:
        print(f"DEBUG: Login error for {user_data.email}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"DEBUG ERROR: {str(e)}")


@router.get("/me", response_model=UserResponse)
async def read_users_me(current_user: User = Depends(get_current_user)):
    """Get current authenticated user profile."""
    return current_user
