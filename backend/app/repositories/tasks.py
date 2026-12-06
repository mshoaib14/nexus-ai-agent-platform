import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models.enums import ApprovalStatus, TaskStatus
from app.models.task import ApprovalRequest, ExecutionStep, Task
from app.models.user import User
from app.repositories.pagination import paginate
from app.schemas.common import PageParams


class TaskRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, task: Task) -> Task:
        self.db.add(task)
        self.db.flush()
        return task

    def get(self, workspace_id: uuid.UUID, task_id: uuid.UUID) -> Task | None:
        return self.db.scalar(select(Task).where(Task.workspace_id == workspace_id, Task.id == task_id))

    def list(
        self,
        workspace_id: uuid.UUID,
        page: PageParams,
        *,
        status: TaskStatus | None = None,
        agent_id: uuid.UUID | None = None,
    ) -> tuple[Sequence[Task], int]:
        statement = select(Task).where(Task.workspace_id == workspace_id)
        if status:
            statement = statement.where(Task.status == status.value)
        if agent_id:
            statement = statement.where(Task.agent_id == agent_id)
        return paginate(self.db, statement.order_by(Task.created_at.desc()), page)

    def claim(self, task_id: uuid.UUID) -> bool:
        """Atomically move a queued task to running, so only one worker ever executes it."""
        claimed = self.db.execute(
            update(Task)
            .where(Task.id == task_id, Task.status == TaskStatus.QUEUED.value)
            .values(status=TaskStatus.RUNNING.value, started_at=func.coalesce(Task.started_at, func.now()))
            .returning(Task.id)
        ).scalar_one_or_none()
        self.db.commit()
        return claimed is not None

    def recent(self, workspace_id: uuid.UUID, limit: int) -> Sequence[Task]:
        statement = (
            select(Task)
            .where(Task.workspace_id == workspace_id)
            .order_by(Task.created_at.desc())
            .limit(limit)
        )
        return self.db.scalars(statement).all()

    def count_by_status(self, workspace_id: uuid.UUID, since: datetime) -> dict[str, int]:
        rows = self.db.execute(
            select(Task.status, func.count())
            .where(Task.workspace_id == workspace_id, Task.created_at >= since)
            .group_by(Task.status)
        ).all()
        return {status: count for status, count in rows}

    def fail_interrupted(self, message: str) -> int:
        """Tasks left queued or running by a stopped process can never finish; mark them failed."""
        result = self.db.execute(
            update(Task)
            .where(Task.status.in_([TaskStatus.QUEUED.value, TaskStatus.RUNNING.value]))
            .values(status=TaskStatus.FAILED.value, error=message, finished_at=func.now())
            .returning(Task.id)
        )
        failed = len(result.all())
        self.db.commit()
        return failed


class StepRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, step: ExecutionStep) -> ExecutionStep:
        self.db.add(step)
        self.db.flush()
        return step

    def for_task(self, task_id: uuid.UUID) -> list[ExecutionStep]:
        statement = (
            select(ExecutionStep).where(ExecutionStep.task_id == task_id).order_by(ExecutionStep.position)
        )
        return list(self.db.scalars(statement))

    def next_position(self, task_id: uuid.UUID) -> int:
        current = self.db.scalar(
            select(func.max(ExecutionStep.position)).where(ExecutionStep.task_id == task_id)
        )
        return (current or 0) + 1


class ApprovalRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, approval: ApprovalRequest) -> ApprovalRequest:
        self.db.add(approval)
        self.db.flush()
        return approval

    def get(self, workspace_id: uuid.UUID, approval_id: uuid.UUID) -> ApprovalRequest | None:
        return self.db.scalar(
            select(ApprovalRequest).where(
                ApprovalRequest.workspace_id == workspace_id, ApprovalRequest.id == approval_id
            )
        )

    def for_task(self, task_id: uuid.UUID) -> list[ApprovalRequest]:
        statement = select(ApprovalRequest).where(ApprovalRequest.task_id == task_id)
        return list(self.db.scalars(statement))

    def list(
        self, workspace_id: uuid.UUID, page: PageParams, *, status: ApprovalStatus | None = None
    ) -> tuple[Sequence[ApprovalRequest], int]:
        statement = select(ApprovalRequest).where(ApprovalRequest.workspace_id == workspace_id)
        if status:
            statement = statement.where(ApprovalRequest.status == status.value)
        return paginate(self.db, statement.order_by(ApprovalRequest.created_at.desc()), page)

    def count_pending(self, workspace_id: uuid.UUID) -> int:
        statement = select(func.count()).where(
            ApprovalRequest.workspace_id == workspace_id,
            ApprovalRequest.status == ApprovalStatus.PENDING.value,
        )
        return self.db.scalar(statement) or 0

    def stamp_decision(
        self, approval: ApprovalRequest, status: ApprovalStatus, decided_by: User, comment: str | None
    ) -> None:
        approval.status = status.value
        approval.decided_by = decided_by
        approval.decided_at = self.db.scalar(select(func.now()))
        approval.comment = comment
        self.db.flush()
