import uuid
from datetime import date, datetime

from pydantic import BaseModel

from app.models.enums import FollowUpStatus, IssueCategory, IssueStatus, Urgency
from app.schemas.common import ApiModel


class IssueOut(ApiModel):
    id: uuid.UUID
    task_id: uuid.UUID | None
    title: str
    summary: str
    category: IssueCategory
    urgency: Urgency
    customer_name: str | None
    status: IssueStatus
    created_at: datetime
    updated_at: datetime


class IssueStatusUpdate(BaseModel):
    status: IssueStatus


class IssueBrief(ApiModel):
    id: uuid.UUID
    title: str
    status: IssueStatus


class FollowUpOut(ApiModel):
    id: uuid.UUID
    task_id: uuid.UUID | None
    issue: IssueBrief | None
    title: str
    details: str | None
    priority: Urgency
    due_date: date | None
    status: FollowUpStatus
    is_overdue: bool
    created_at: datetime
    updated_at: datetime


class FollowUpStatusUpdate(BaseModel):
    status: FollowUpStatus
