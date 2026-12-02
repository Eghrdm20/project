"""User schemas."""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field, ConfigDict


class UserBase(BaseModel):
    """Base user schema."""
    email: EmailStr
    full_name: Optional[str] = None
    native_language: str = Field(default="en", pattern="^[a-z]{2}$")
    target_language: str = Field(default="es", pattern="^[a-z]{2}$")
    proficiency_level: str = Field(default="beginner", pattern="^(beginner|intermediate|advanced)$")
    daily_goal_minutes: int = Field(default=15, ge=5, le=120)


class UserCreate(UserBase):
    """Schema for creating a user."""
    password: str = Field(..., min_length=8, max_length=128)


class UserUpdate(BaseModel):
    """Schema for updating a user."""
    full_name: Optional[str] = None
    native_language: Optional[str] = Field(default=None, pattern="^[a-z]{2}$")
    target_language: Optional[str] = Field(default=None, pattern="^[a-z]{2}$")
    proficiency_level: Optional[str] = Field(default=None, pattern="^(beginner|intermediate|advanced)$")
    learning_goals: Optional[str] = None
    daily_goal_minutes: Optional[int] = Field(default=None, ge=5, le=120)
    is_active: Optional[bool] = None


class UserResponse(UserBase):
    """Schema for user response."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class Token(BaseModel):
    """Token schema."""
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    """Token data schema."""
    user_id: Optional[int] = None
    email: Optional[str] = None