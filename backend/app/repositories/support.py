import re
import uuid
from collections.abc import Sequence

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.enums import IssueStatus
from app.models.support import FollowUp, SupportIssue
from app.repositories.pagination import paginate
from app.schemas.common import PageParams

_MIN_SEARCH_TERM_LENGTH = 3
_LIKE_SPECIAL = re.compile(r"([\\%_])")


def _like_pattern(term: str) -> str:
    return f"%{_LIKE_SPECIAL.sub(r'\\\1', term)}%"


class SupportIssueRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, issue: SupportIssue) -> SupportIssue:
        self.db.add(issue)
        self.db.flush()
        return issue

    def get(self, workspace_id: uuid.UUID, issue_id: uuid.UUID) -> SupportIssue | None:
        return self.db.scalar(
            select(SupportIssue).where(SupportIssue.workspace_id == workspace_id, SupportIssue.id == issue_id)
        )

    def search_open(self, workspace_id: uuid.UUID, query: str, limit: int) -> Sequence[SupportIssue]:
        terms = [t for t in re.findall(r"\w+", query.lower()) if len(t) >= _MIN_SEARCH_TERM_LENGTH]
        if not terms:
            return []
        searchable = [SupportIssue.title, SupportIssue.summary, SupportIssue.customer_name]
        matches_any_term = or_(*(column.ilike(_like_pattern(t)) for t in terms for column in searchable))
        statement = (
            select(SupportIssue)
            .where(
                SupportIssue.workspace_id == workspace_id,
                SupportIssue.status == IssueStatus.OPEN.value,
                matches_any_term,
            )
            .order_by(SupportIssue.created_at.desc())
            .limit(limit)
        )
        return self.db.scalars(statement).all()

    def list(
        self, workspace_id: uuid.UUID, page: PageParams, *, status: str | None = None
    ) -> tuple[Sequence[SupportIssue], int]:
        statement = select(SupportIssue).where(SupportIssue.workspace_id == workspace_id)
        if status:
            statement = statement.where(SupportIssue.status == status)
        return paginate(self.db, statement.order_by(SupportIssue.created_at.desc()), page)


class FollowUpRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, follow_up: FollowUp) -> FollowUp:
        self.db.add(follow_up)
        self.db.flush()
        return follow_up

    def get(self, workspace_id: uuid.UUID, follow_up_id: uuid.UUID) -> FollowUp | None:
        return self.db.scalar(
            select(FollowUp).where(FollowUp.workspace_id == workspace_id, FollowUp.id == follow_up_id)
        )

    def list(
        self, workspace_id: uuid.UUID, page: PageParams, *, status: str | None = None
    ) -> tuple[Sequence[FollowUp], int]:
        statement = select(FollowUp).where(FollowUp.workspace_id == workspace_id)
        if status:
            statement = statement.where(FollowUp.status == status)
        return paginate(self.db, statement.order_by(FollowUp.created_at.desc()), page)
