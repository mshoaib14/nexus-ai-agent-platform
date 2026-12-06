import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, Timestamps, UUIDPrimaryKey, enum_check
from app.models.agent import Agent
from app.models.enums import ApprovalStatus, StepKind, StepStatus, TaskStatus
from app.models.user import User


class Task(UUIDPrimaryKey, Timestamps, Base):
    __tablename__ = "tasks"

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    agent_id: Mapped[uuid.UUID] = mapped_column(nullable=False, index=True)
    created_by_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    input: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default=TaskStatus.QUEUED.value)
    result: Mapped[str | None] = mapped_column(Text)
    error: Mapped[str | None] = mapped_column(String(1000))
    provider: Mapped[str | None] = mapped_column(String(50))
    model: Mapped[str | None] = mapped_column(String(100))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    agent: Mapped[Agent] = relationship(lazy="joined", foreign_keys=[agent_id], viewonly=True)
    created_by: Mapped[User | None] = relationship(lazy="joined")
    steps: Mapped[list["ExecutionStep"]] = relationship(
        order_by="ExecutionStep.position", cascade="all, delete-orphan", passive_deletes=True
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["agent_id", "workspace_id"],
            ["agents.id", "agents.workspace_id"],
            name="fk_tasks_agent_workspace",
        ),
        UniqueConstraint("id", "workspace_id", name="uq_tasks_id_workspace"),
        CheckConstraint(enum_check("status", TaskStatus), name="status_valid"),
        Index("ix_tasks_workspace_created", "workspace_id", "created_at"),
    )


class ExecutionStep(UUIDPrimaryKey, Base):
    __tablename__ = "execution_steps"

    task_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    kind: Mapped[str] = mapped_column(String(30), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    content: Mapped[str | None] = mapped_column(Text)
    tool_name: Mapped[str | None] = mapped_column(String(50))
    tool_call_id: Mapped[str | None] = mapped_column(String(100))
    arguments: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    output: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    error: Mapped[str | None] = mapped_column(String(1000))
    duration_ms: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.clock_timestamp()
    )
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        UniqueConstraint("task_id", "position"),
        CheckConstraint(enum_check("kind", StepKind), name="kind_valid"),
        CheckConstraint(enum_check("status", StepStatus), name="status_valid"),
        CheckConstraint(
            "kind <> 'tool_call' OR (tool_name IS NOT NULL AND tool_call_id IS NOT NULL)",
            name="tool_call_has_tool",
        ),
    )


class ApprovalRequest(UUIDPrimaryKey, Timestamps, Base):
    __tablename__ = "approval_requests"

    workspace_id: Mapped[uuid.UUID] = mapped_column(nullable=False)
    task_id: Mapped[uuid.UUID] = mapped_column(nullable=False, index=True)
    step_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("execution_steps.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False, default=ApprovalStatus.PENDING.value)
    decided_by_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    comment: Mapped[str | None] = mapped_column(String(1000))

    task: Mapped[Task] = relationship(lazy="joined", foreign_keys=[task_id], viewonly=True)
    step: Mapped[ExecutionStep] = relationship(lazy="joined")
    decided_by: Mapped[User | None] = relationship(lazy="joined")

    __table_args__ = (
        ForeignKeyConstraint(
            ["task_id", "workspace_id"],
            ["tasks.id", "tasks.workspace_id"],
            ondelete="CASCADE",
            name="fk_approval_requests_task_workspace",
        ),
        CheckConstraint(enum_check("status", ApprovalStatus), name="status_valid"),
        Index("ix_approval_requests_workspace_status", "workspace_id", "status"),
    )
