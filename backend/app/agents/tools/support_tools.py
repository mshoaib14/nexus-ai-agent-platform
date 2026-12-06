import uuid
from datetime import timedelta
from typing import Annotated, Any

from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import func, select

from app.agents.tools.base import Tool, ToolContext, ToolExecutionError
from app.models.enums import IssueCategory, Urgency
from app.models.support import FollowUp, SupportIssue
from app.repositories.support import FollowUpRepository, SupportIssueRepository

ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=200)]
LongText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
MAX_SEARCH_RESULTS = 10
MAX_DUE_IN_DAYS = 60


class SearchIssuesArguments(BaseModel):
    query: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=200)] = Field(
        description="Words to look for in open issues, such as a customer name or a short description."
    )
    limit: int = Field(default=5, ge=1, le=MAX_SEARCH_RESULTS)


class SearchIssuesTool(Tool[SearchIssuesArguments]):
    name = "search_issues"
    title = "Search open issues"
    description = (
        "Search this workspace's open support issues. Use it before logging an issue to avoid duplicates."
    )
    arguments_model = SearchIssuesArguments

    def execute(self, arguments: SearchIssuesArguments, context: ToolContext) -> dict[str, Any]:
        issues = SupportIssueRepository(context.db).search_open(
            context.workspace.id, arguments.query, arguments.limit
        )
        return {
            "matches": [
                {
                    "issue_id": str(issue.id),
                    "title": issue.title,
                    "customer_name": issue.customer_name,
                    "urgency": issue.urgency,
                    "category": issue.category,
                }
                for issue in issues
            ]
        }


class LogIssueArguments(BaseModel):
    title: ShortText = Field(description="One-line description of the problem.")
    summary: LongText = Field(
        description="The key facts: what happened, impact, and what the customer wants."
    )
    category: IssueCategory
    urgency: Urgency
    customer_name: Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)] | None = None


class LogIssueTool(Tool[LogIssueArguments]):
    name = "log_issue"
    title = "Log support issue"
    description = "Record a classified customer issue in the workspace's issue list."
    arguments_model = LogIssueArguments

    def execute(self, arguments: LogIssueArguments, context: ToolContext) -> dict[str, Any]:
        issue = SupportIssueRepository(context.db).add(
            SupportIssue(
                workspace_id=context.workspace.id,
                task_id=context.task.id,
                title=arguments.title,
                summary=arguments.summary,
                category=arguments.category.value,
                urgency=arguments.urgency.value,
                customer_name=arguments.customer_name or None,
            )
        )
        return {"issue_id": str(issue.id), "title": issue.title, "urgency": issue.urgency}


class CreateFollowUpArguments(BaseModel):
    title: ShortText = Field(description="The action someone on the team needs to take.")
    details: LongText | None = None
    priority: Urgency
    issue_id: uuid.UUID | None = Field(
        default=None, description="The logged issue this follow-up belongs to."
    )
    due_in_days: int | None = Field(default=None, ge=0, le=MAX_DUE_IN_DAYS)


class CreateFollowUpTool(Tool[CreateFollowUpArguments]):
    name = "create_follow_up"
    title = "Create follow-up task"
    description = "Create an internal follow-up task for the team, optionally linked to a logged issue."
    arguments_model = CreateFollowUpArguments

    def execute(self, arguments: CreateFollowUpArguments, context: ToolContext) -> dict[str, Any]:
        if arguments.issue_id and not SupportIssueRepository(context.db).get(
            context.workspace.id, arguments.issue_id
        ):
            raise ToolExecutionError(f"Issue {arguments.issue_id} does not exist in this workspace")
        due_date = None
        if arguments.due_in_days is not None:
            today = context.db.scalar(select(func.current_date()))
            due_date = today + timedelta(days=arguments.due_in_days) if today else None
        follow_up = FollowUpRepository(context.db).add(
            FollowUp(
                workspace_id=context.workspace.id,
                task_id=context.task.id,
                issue_id=arguments.issue_id,
                title=arguments.title,
                details=arguments.details,
                priority=arguments.priority.value,
                due_date=due_date,
            )
        )
        return {
            "follow_up_id": str(follow_up.id),
            "title": follow_up.title,
            "due_date": due_date.isoformat() if due_date else None,
        }
