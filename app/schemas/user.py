"""
Pydantic schemas for User-related request/response validation.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models.user import UserRole


# ── Request Schemas ──────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    """Schema for registering a new user."""
    username: str = Field(..., min_length=3, max_length=50, examples=["john_doe"])
    email: EmailStr = Field(..., examples=["john@example.com"])
    password: str = Field(..., min_length=6, max_length=128, examples=["strongpassword123"])
    full_name: Optional[str] = Field(None, max_length=100, examples=["John Doe"])
    role: UserRole = Field(default=UserRole.VIEWER, examples=["viewer"])

    @field_validator("username")
    @classmethod
    def username_alphanumeric(cls, v: str) -> str:
        if not v.replace("_", "").replace("-", "").isalnum():
            raise ValueError("Username must contain only letters, numbers, hyphens, and underscores")
        return v.lower()


class UserUpdate(BaseModel):
    """Schema for updating an existing user (partial update)."""
    full_name: Optional[str] = Field(None, max_length=100)
    email: Optional[EmailStr] = None
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None


class UserLogin(BaseModel):
    """Schema for login credentials."""
    username: str = Field(..., examples=["john_doe"])
    password: str = Field(..., examples=["strongpassword123"])


# ── Response Schemas ─────────────────────────────────────────────────────────

class UserResponse(BaseModel):
    """Public-facing user representation (password excluded)."""
    id: int
    username: str
    email: str
    full_name: Optional[str]
    role: UserRole
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    """JWT token response after successful authentication."""
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
