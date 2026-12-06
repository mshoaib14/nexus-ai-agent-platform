import uuid
from datetime import date

from sqlalchemy import CheckConstraint, Date, ForeignKey, Index, String, Text, and_, func
from sqlalchemy.orm import Mapped, column_property, mapped_column, relationship

from app.db.base import Base, Timestamps, UUIDPrimaryKey, enum_check
from app.models.enums import FollowUpStatus, IssueCategory, IssueStatus, Urgency


class SupportIssue(UUIDPrimaryKey, Timestamps, Base):
    __tablename__ = "support_issues"

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    task_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("tasks.id", ondelete="SET NULL"))
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(20), nullable=False)
    urgency: Mapped[str] = mapped_column(String(20), nullable=False)
    customer_name: Mapped[str | None] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(20), nullable=False, default=IssueStatus.OPEN.value)

    __table_args__ = (
        CheckConstraint(enum_check("category", IssueCategory), name="category_valid"),
        CheckConstraint(enum_check("urgency", Urgency), name="urgency_valid"),
        CheckConstraint(enum_check("status", IssueStatus), name="status_valid"),
        Index("ix_support_issues_workspace_status", "workspace_id", "status"),
    )


class FollowUp(UUIDPrimaryKey, Timestamps, Base):
    __tablename__ = "follow_ups"

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    task_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("tasks.id", ondelete="SET NULL"))
    issue_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("support_issues.id", ondelete="SET NULL"))
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    details: Mapped[str | None] = mapped_column(Text)
    priority: Mapped[str] = mapped_column(String(20), nullable=False)
    due_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default=FollowUpStatus.OPEN.value)

    # Judged by the database's calendar date, the same one used to set due dates.
    is_overdue: Mapped[bool] = column_property(
        and_(status == FollowUpStatus.OPEN.value, due_date < func.current_date())
    )

    issue: Mapped[SupportIssue | None] = relationship(lazy="joined")

    __table_args__ = (
        CheckConstraint(enum_check("priority", Urgency), name="priority_valid"),
        CheckConstraint(enum_check("status", FollowUpStatus), name="status_valid"),
        Index("ix_follow_ups_workspace_status", "workspace_id", "status"),
    )
