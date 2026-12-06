import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.models.enums import TaskStatus, Urgency
from app.repositories.agents import AgentRepository
from app.repositories.support import FollowUpRepository, SupportIssueRepository
from app.repositories.tasks import ApprovalRepository, TaskRepository
from app.schemas.dashboard import DashboardOut, FollowUpCounts
from app.schemas.tasks import TaskSummary

PERIOD_DAYS = 30
RECENT_TASKS = 5


class DashboardService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def overview(self, workspace_id: uuid.UUID) -> DashboardOut:
        since = datetime.now(UTC) - timedelta(days=PERIOD_DAYS)
        tasks = TaskRepository(self.db)
        by_status = tasks.count_by_status(workspace_id, since)
        by_urgency = SupportIssueRepository(self.db).count_open_by_urgency(workspace_id)
        open_follow_ups, overdue = FollowUpRepository(self.db).count_open(workspace_id)
        return DashboardOut(
            period_days=PERIOD_DAYS,
            tasks_by_status={status: by_status.get(status.value, 0) for status in TaskStatus},
            pending_approvals=ApprovalRepository(self.db).count_pending(workspace_id),
            open_issues_by_urgency={urgency: by_urgency.get(urgency.value, 0) for urgency in Urgency},
            follow_ups=FollowUpCounts(open=open_follow_ups, overdue=overdue),
            active_agents=AgentRepository(self.db).count_active(workspace_id),
            recent_tasks=[TaskSummary.model_validate(t) for t in tasks.recent(workspace_id, RECENT_TASKS)],
        )
