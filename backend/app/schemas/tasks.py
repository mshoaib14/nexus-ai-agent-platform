import uuid
from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, StringConstraints

from app.models.enums import ApprovalStatus, StepKind, StepStatus, TaskStatus
from app.schemas.common import ApiModel

TaskTitle = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=200)]
TaskInput = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Comment = Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)]


class TaskCreate(BaseModel):
    agent_id: uuid.UUID
    title: TaskTitle
    input: TaskInput


class UserBrief(ApiModel):
    id: uuid.UUID
    full_name: str


class AgentBrief(ApiModel):
    id: uuid.UUID
    name: str


class TaskBrief(ApiModel):
    id: uuid.UUID
    title: str
    status: TaskStatus
    agent: AgentBrief


class TaskSummary(TaskBrief):
    provider: str | None
    model: str | None
    error: str | None
    created_by: UserBrief | None
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None


class ApprovalBrief(ApiModel):
    id: uuid.UUID
    status: ApprovalStatus
    comment: str | None
    decided_by: UserBrief | None
    decided_at: datetime | None


class StepOut(ApiModel):
    id: uuid.UUID
    position: int
    kind: StepKind
    status: StepStatus
    content: str | None
    tool_name: str | None
    arguments: dict[str, Any] | None
    output: dict[str, Any] | None
    error: str | None
    duration_ms: int | None
    created_at: datetime
    finished_at: datetime | None
    approval: ApprovalBrief | None = None


class TaskDetail(TaskSummary):
    input: str
    result: str | None
    steps: list[StepOut]


class StepBrief(ApiModel):
    id: uuid.UUID
    tool_name: str | None
    arguments: dict[str, Any] | None
    status: StepStatus


class ApprovalOut(ApprovalBrief):
    created_at: datetime
    task: TaskBrief
    step: StepBrief


class ApprovalDecision(BaseModel):
    decision: Literal["approve", "reject"]
    comment: Comment | None = None
