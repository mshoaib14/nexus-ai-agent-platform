from app.models.enums import TaskStatus, Urgency
from app.schemas.common import ApiModel
from app.schemas.tasks import TaskSummary


class FollowUpCounts(ApiModel):
    open: int
    overdue: int


class DashboardOut(ApiModel):
    period_days: int
    tasks_by_status: dict[TaskStatus, int]
    pending_approvals: int
    open_issues_by_urgency: dict[Urgency, int]
    follow_ups: FollowUpCounts
    active_agents: int
    recent_tasks: list[TaskSummary]
