import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models.enums import ApprovalStatus, TaskStatus
from app.models.task import ApprovalRequest
from app.models.workspace import WorkspaceMember
from app.repositories.tasks import ApprovalRepository
from app.schemas.tasks import ApprovalDecision

_DECISIONS = {"approve": ApprovalStatus.APPROVED, "reject": ApprovalStatus.REJECTED}


class ApprovalService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.approvals = ApprovalRepository(db)

    def decide(
        self, manager: WorkspaceMember, approval_id: uuid.UUID, decision: ApprovalDecision
    ) -> tuple[ApprovalRequest, bool]:
        """Record a decision. Returns the approval and whether its task is ready to resume."""
        approval = self.approvals.get(manager.workspace_id, approval_id)
        if approval is None:
            raise NotFoundError("Approval request not found")
        if approval.status != ApprovalStatus.PENDING:
            raise ConflictError(f"This request was already {approval.status}", code="already_decided")
        if approval.task.status != TaskStatus.AWAITING_APPROVAL:
            raise ConflictError("The task is no longer waiting for approval", code="task_not_waiting")
        self.approvals.stamp_decision(approval, _DECISIONS[decision.decision], manager.user, decision.comment)
        still_pending = any(
            a.status == ApprovalStatus.PENDING for a in self.approvals.for_task(approval.task_id)
        )
        if not still_pending:
            approval.task.status = TaskStatus.QUEUED.value
        self.db.commit()
        return approval, not still_pending
