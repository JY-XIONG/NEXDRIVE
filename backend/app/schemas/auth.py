from datetime import datetime

from pydantic import EmailStr, Field

from app.schemas.common import ORMModel, StrictInput


class RegisterRequest(StrictInput):
    username: str = Field(min_length=3, max_length=50, pattern=r"^[\w\u4e00-\u9fff.-]+$")
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(StrictInput):
    username: str = Field(min_length=1, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class UserResponse(ORMModel):
    id: int
    username: str
    email: EmailStr
    created_at: datetime
    updated_at: datetime


class TokenResponse(ORMModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
