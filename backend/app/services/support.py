import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models.enums import FollowUpStatus, IssueStatus
from app.models.support import FollowUp, SupportIssue
from app.repositories.support import FollowUpRepository, SupportIssueRepository


class SupportService:
    """Status changes people make to the issues and follow-ups agents record."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.issues = SupportIssueRepository(db)
        self.follow_ups = FollowUpRepository(db)

    def get_issue(self, workspace_id: uuid.UUID, issue_id: uuid.UUID) -> SupportIssue:
        issue = self.issues.get(workspace_id, issue_id)
        if issue is None:
            raise NotFoundError("Issue not found")
        return issue

    def set_issue_status(
        self, workspace_id: uuid.UUID, issue_id: uuid.UUID, status: IssueStatus
    ) -> SupportIssue:
        issue = self.get_issue(workspace_id, issue_id)
        issue.status = status.value
        self.db.commit()
        return issue

    def set_follow_up_status(
        self, workspace_id: uuid.UUID, follow_up_id: uuid.UUID, status: FollowUpStatus
    ) -> FollowUp:
        follow_up = self.follow_ups.get(workspace_id, follow_up_id)
        if follow_up is None:
            raise NotFoundError("Follow-up not found")
        follow_up.status = status.value
        self.db.commit()
        self.db.refresh(follow_up)  # reload is_overdue, which the database computes
        return follow_up
