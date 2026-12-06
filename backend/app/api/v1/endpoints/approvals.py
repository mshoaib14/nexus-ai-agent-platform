import uuid
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Query

from app.api.deps import DbSession, Dispatcher, ManagerMembership, Membership
from app.models.enums import ApprovalStatus
from app.repositories.tasks import ApprovalRepository
from app.schemas.common import Page, PageParams, page_params
from app.schemas.tasks import ApprovalDecision, ApprovalOut
from app.services.approvals import ApprovalService

router = APIRouter(prefix="/workspaces/{workspace_id}/approvals", tags=["approvals"])


@router.get("", response_model=Page[ApprovalOut])
def list_approvals(
    membership: Membership,
    db: DbSession,
    page: Annotated[PageParams, Depends(page_params)],
    status_filter: Annotated[ApprovalStatus | None, Query(alias="status")] = None,
) -> Page[ApprovalOut]:
    approvals, total = ApprovalRepository(db).list(membership.workspace_id, page, status=status_filter)
    return Page(
        items=[ApprovalOut.model_validate(a) for a in approvals],
        total=total,
        limit=page.limit,
        offset=page.offset,
    )


@router.post("/{approval_id}/decision", response_model=ApprovalOut)
def decide(
    approval_id: uuid.UUID,
    decision: ApprovalDecision,
    manager: ManagerMembership,
    db: DbSession,
    background: BackgroundTasks,
    dispatch: Dispatcher,
) -> ApprovalOut:
    """Approve or reject a protected tool call. Once every call is decided, the task resumes."""
    approval, resume = ApprovalService(db).decide(manager, approval_id, decision)
    if resume:
        background.add_task(dispatch, approval.task_id)
    return ApprovalOut.model_validate(approval)
