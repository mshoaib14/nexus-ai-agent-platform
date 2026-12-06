import uuid
from typing import Annotated, Any

from pydantic import BaseModel, Field, StringConstraints

from app.agents.tools.base import Tool, ToolContext, ToolExecutionError
from app.models.enums import Urgency
from app.services.webhooks import WebhookDeliveryError, post_notification


class NotifyTeamArguments(BaseModel):
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=5, max_length=2000)] = Field(
        description="The alert to send to the team channel."
    )
    urgency: Urgency
    issue_id: uuid.UUID | None = None


class NotifyTeamTool(Tool[NotifyTeamArguments]):
    name = "notify_team"
    title = "Notify team channel"
    description = (
        "Send an alert to the team's chat channel through the workspace webhook. "
        "Use it only for urgent issues; a manager must approve every call."
    )
    arguments_model = NotifyTeamArguments
    requires_approval = True

    def execute(self, arguments: NotifyTeamArguments, context: ToolContext) -> dict[str, Any]:
        url = context.workspace.team_webhook_url
        if not url:
            raise ToolExecutionError("No team webhook is configured for this workspace")
        payload = {
            "text": f"[{arguments.urgency.value.upper()}] {arguments.message}",
            "source": "nexus",
            "task_id": str(context.task.id),
            "issue_id": str(arguments.issue_id) if arguments.issue_id else None,
        }
        try:
            status_code = post_notification(url, payload, context.settings)
        except WebhookDeliveryError as exc:
            raise ToolExecutionError(str(exc)) from exc
        return {"delivered": True, "status_code": status_code}
