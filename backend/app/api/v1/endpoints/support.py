import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import DbSession, Membership
from app.models.enums import FollowUpStatus, IssueStatus, Urgency
from app.repositories.support import FollowUpRepository, SupportIssueRepository
from app.schemas.common import Page, PageParams, page_params
from app.schemas.support import FollowUpOut, FollowUpStatusUpdate, IssueOut, IssueStatusUpdate
from app.services.support import SupportService

router = APIRouter(prefix="/workspaces/{workspace_id}", tags=["support"])


@router.get("/issues", response_model=Page[IssueOut])
def list_issues(
    membership: Membership,
    db: DbSession,
    page: Annotated[PageParams, Depends(page_params)],
    status_filter: Annotated[IssueStatus | None, Query(alias="status")] = None,
    urgency: Urgency | None = None,
) -> Page[IssueOut]:
    issues, total = SupportIssueRepository(db).list(
        membership.workspace_id, page, status=status_filter, urgency=urgency
    )
    return Page(
        items=[IssueOut.model_validate(i) for i in issues], total=total, limit=page.limit, offset=page.offset
    )


@router.get("/issues/{issue_id}", response_model=IssueOut)
def get_issue(issue_id: uuid.UUID, membership: Membership, db: DbSession) -> IssueOut:
    return IssueOut.model_validate(SupportService(db).get_issue(membership.workspace_id, issue_id))


@router.patch("/issues/{issue_id}", response_model=IssueOut)
def update_issue(
    issue_id: uuid.UUID, change: IssueStatusUpdate, membership: Membership, db: DbSession
) -> IssueOut:
    """Resolve or reopen an issue."""
    issue = SupportService(db).set_issue_status(membership.workspace_id, issue_id, change.status)
    return IssueOut.model_validate(issue)


@router.get("/follow-ups", response_model=Page[FollowUpOut])
def list_follow_ups(
    membership: Membership,
    db: DbSession,
    page: Annotated[PageParams, Depends(page_params)],
    status_filter: Annotated[FollowUpStatus | None, Query(alias="status")] = None,
) -> Page[FollowUpOut]:
    follow_ups, total = FollowUpRepository(db).list(membership.workspace_id, page, status=status_filter)
    return Page(
        items=[FollowUpOut.model_validate(f) for f in follow_ups],
        total=total,
        limit=page.limit,
        offset=page.offset,
    )


@router.patch("/follow-ups/{follow_up_id}", response_model=FollowUpOut)
def update_follow_up(
    follow_up_id: uuid.UUID, change: FollowUpStatusUpdate, membership: Membership, db: DbSession
) -> FollowUpOut:
    """Mark a follow-up done, or open it again."""
    follow_up = SupportService(db).set_follow_up_status(membership.workspace_id, follow_up_id, change.status)
    return FollowUpOut.model_validate(follow_up)
