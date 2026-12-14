"""Pydantic schemas for auth endpoints.

These define what the API accepts (request bodies) and returns (responses).
FastAPI validates incoming JSON against these automatically.
"""

import re

from pydantic import BaseModel, EmailStr, field_validator, model_validator

# Simple regex: requires at least one @, a dot after it, no spaces.
# Full RFC-5321 validation needs the email-validator library which we're not adding.
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class SignupRequest(BaseModel):
    name: str
    email: str
    password: str

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Name is required.")
        if len(value) > 100:
            raise ValueError("Name must be 100 characters or fewer.")
        return value

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        value = value.strip().lower()
        if not _EMAIL_RE.match(value):
            raise ValueError("Enter a valid email address.")
        return value

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if len(value) < 8:
            raise ValueError("Password must be at least 8 characters.")
        # bcrypt silently truncates at 72 bytes; reject anything longer here
        # so the user knows what they set is exactly what protects their account.
        if len(value.encode("utf-8")) > 64:
            raise ValueError("Password must be 64 bytes or fewer.")
        return value


class LoginRequest(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def normalise_email(cls, value: str) -> str:
        return value.strip().lower()


class TokenResponse(BaseModel):
    """Returned by /signup and /login."""
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    """Returned by /auth/me. Never exposes password_hash."""
    id: int
    name: str
    email: str
    role: str
    has_completed_assessment: bool

    model_config = {"from_attributes": True}
