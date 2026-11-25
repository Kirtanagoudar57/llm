import re
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict, field_validator


class UserRegisterRequest(BaseModel):
    """Payload for registering a new user."""
    full_name: str = Field(..., min_length=2, max_length=128, description="User's full name")
    email: str = Field(..., max_length=128, description="Valid email address")
    username: str = Field(..., min_length=3, max_length=64, description="Unique username")
    password: str = Field(..., min_length=6, max_length=128, description="Password (min 6 characters)")

    @field_validator("full_name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        clean = v.strip()
        if not clean:
            raise ValueError("Full name cannot be empty.")
        return clean

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        clean = v.strip().lower()
        # Basic robust email regex
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", clean):
            raise ValueError("Invalid email format.")
        return clean

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str) -> str:
        clean = v.strip()
        if not re.match(r"^[a-zA-Z0-9_-]{3,64}$", clean):
            raise ValueError("Username must be 3-64 characters and contain only letters, numbers, underscores, or hyphens.")
        return clean

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        if len(v) < 6:
            raise ValueError("Password must be at least 6 characters.")
        return v


class UserLoginRequest(BaseModel):
    """Payload for logging in."""
    email_or_username: str = Field(..., min_length=1, description="Registered email or username")
    password: str = Field(..., min_length=1, description="Account password")


class UserResponse(BaseModel):
    """User profile response without sensitive data."""
    id: int
    full_name: str
    username: str
    email: str
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    """JWT response structure upon successful login."""
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
