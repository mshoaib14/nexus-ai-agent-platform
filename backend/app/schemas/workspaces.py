import uuid
from datetime import datetime
from typing import Literal

from pydantic import AnyHttpUrl, BaseModel, EmailStr, field_validator

from app.models.enums import MemberRole
from app.schemas.auth import Name, UserOut
from app.schemas.common import ApiModel

MAX_WEBHOOK_URL_LENGTH = 2000


class WorkspaceCreate(BaseModel):
    name: Name


class WorkspaceUpdate(BaseModel):
    name: Name | None = None
    # An empty string removes the webhook.
    team_webhook_url: AnyHttpUrl | Literal[""] | None = None

    @field_validator("team_webhook_url")
    @classmethod
    def _limit_length(cls, value: AnyHttpUrl | str | None) -> AnyHttpUrl | str | None:
        if value and len(str(value)) > MAX_WEBHOOK_URL_LENGTH:
            raise ValueError(f"The URL must be at most {MAX_WEBHOOK_URL_LENGTH} characters")
        return value


class WorkspaceOut(ApiModel):
    id: uuid.UUID
    name: str
    team_webhook_url: str | None
    created_at: datetime


class WorkspaceWithRoleOut(WorkspaceOut):
    role: MemberRole


class MemberAdd(BaseModel):
    email: EmailStr
    role: MemberRole = MemberRole.MEMBER

    @field_validator("role")
    @classmethod
    def _not_owner(cls, value: MemberRole) -> MemberRole:
        if value == MemberRole.OWNER:
            raise ValueError("A workspace has a single owner; choose admin or member")
        return value


class MemberOut(ApiModel):
    id: uuid.UUID
    role: MemberRole
    user: UserOut
    created_at: datetime
