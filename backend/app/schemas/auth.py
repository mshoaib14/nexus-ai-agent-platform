import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, EmailStr, Field, StringConstraints

from app.models.enums import MemberRole
from app.schemas.common import ApiModel

MIN_PASSWORD_LENGTH = 10

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Password = Annotated[str, Field(min_length=MIN_PASSWORD_LENGTH, max_length=128)]


class RegisterRequest(BaseModel):
    email: EmailStr
    password: Password
    full_name: Name
    workspace_name: Name


class LoginRequest(BaseModel):
    email: EmailStr
    password: Annotated[str, Field(min_length=1, max_length=128)]


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"  # noqa: S105 - OAuth token type, not a secret
    expires_in: int


class UserOut(ApiModel):
    id: uuid.UUID
    email: str
    full_name: str
    created_at: datetime


class MembershipOut(BaseModel):
    workspace_id: uuid.UUID
    workspace_name: str
    role: MemberRole


class ProfileOut(UserOut):
    memberships: list[MembershipOut]
