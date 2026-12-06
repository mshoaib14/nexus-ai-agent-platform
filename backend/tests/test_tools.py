import uuid
from typing import Any

import pytest
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.tools.base import ToolContext, ToolExecutionError
from app.agents.tools.registry import get_tool
from app.core.config import get_settings
from app.models import FollowUp, SupportIssue, Task, Workspace
from app.services.webhooks import WebhookDeliveryError, check_destination
from tests.conftest import CreateAgent, RegisterAccount, WebhookReceiver


@pytest.fixture
def context(db: Session, register: RegisterAccount, create_agent: CreateAgent) -> ToolContext:
    account = register()
    agent = create_agent(account)
    workspace = db.get(Workspace, uuid.UUID(account.workspace_id))
    assert workspace is not None
    task = Task(
        workspace_id=workspace.id,
        agent_id=uuid.UUID(agent["id"]),
        title="Triage inbox",
        input="Customer complaints",
    )
    db.add(task)
    db.commit()
    return ToolContext(db=db, settings=get_settings(), workspace=workspace, task=task)


def run(name: str, arguments: dict[str, Any], context: ToolContext) -> dict[str, Any]:
    tool = get_tool(name)
    assert tool is not None
    return tool.execute(tool.parse_arguments(arguments), context)


def test_log_issue_creates_a_record_linked_to_the_task(context: ToolContext) -> None:
    output = run(
        "log_issue",
        {
            "title": "Charged twice for order 1042",
            "summary": "Customer was billed twice and wants a refund.",
            "category": "billing",
            "urgency": "high",
            "customer_name": "Maria Lopez",
        },
        context,
    )
    issue = context.db.get(SupportIssue, uuid.UUID(output["issue_id"]))
    assert issue is not None
    assert (issue.category, issue.urgency, issue.status) == ("billing", "high", "open")
    assert issue.task_id == context.task.id
    assert issue.workspace_id == context.workspace.id


def test_log_issue_rejects_invalid_classification(context: ToolContext) -> None:
    tool = get_tool("log_issue")
    assert tool is not None
    with pytest.raises(ValidationError):
        tool.parse_arguments({"title": "Broken", "summary": "x", "category": "weather", "urgency": "panic"})


def test_search_issues_finds_open_matches_only_in_this_workspace(context: ToolContext, db: Session) -> None:
    run(
        "log_issue",
        {
            "title": "Parcel lost",
            "summary": "Lost parcel",
            "category": "delivery",
            "urgency": "normal",
            "customer_name": "Tom Reed",
        },
        context,
    )
    resolved = run(
        "log_issue",
        {"title": "Parcel late", "summary": "Late parcel", "category": "delivery", "urgency": "low"},
        context,
    )
    resolved_issue = db.get(SupportIssue, uuid.UUID(resolved["issue_id"]))
    assert resolved_issue is not None
    resolved_issue.status = "resolved"
    other_workspace = Workspace(name="Elsewhere")
    db.add(other_workspace)
    db.flush()
    db.add(
        SupportIssue(
            workspace_id=other_workspace.id,
            title="Parcel stolen",
            summary="Parcel",
            category="delivery",
            urgency="high",
        )
    )
    db.commit()

    matches = run("search_issues", {"query": "parcel Tom"}, context)["matches"]
    assert [m["title"] for m in matches] == ["Parcel lost"]
    assert run("search_issues", {"query": "100% _"}, context)["matches"] == []


def test_create_follow_up_links_issue_and_sets_due_date(context: ToolContext) -> None:
    issue = run(
        "log_issue",
        {"title": "Login loop", "summary": "Cannot sign in", "category": "account", "urgency": "high"},
        context,
    )
    output = run(
        "create_follow_up",
        {
            "title": "Reset the customer's session",
            "priority": "high",
            "issue_id": issue["issue_id"],
            "due_in_days": 1,
        },
        context,
    )
    follow_up = context.db.get(FollowUp, uuid.UUID(output["follow_up_id"]))
    assert follow_up is not None
    assert str(follow_up.issue_id) == issue["issue_id"]
    assert follow_up.due_date is not None and output["due_date"] == follow_up.due_date.isoformat()


def test_create_follow_up_refuses_issue_from_another_workspace(context: ToolContext, db: Session) -> None:
    other = Workspace(name="Elsewhere")
    db.add(other)
    db.flush()
    foreign_issue = SupportIssue(
        workspace_id=other.id, title="Not yours", summary="x", category="other", urgency="low"
    )
    db.add(foreign_issue)
    db.commit()
    with pytest.raises(ToolExecutionError, match="does not exist in this workspace"):
        run(
            "create_follow_up",
            {"title": "Sneaky follow-up", "priority": "low", "issue_id": str(foreign_issue.id)},
            context,
        )
    assert db.scalars(select(FollowUp)).all() == []


def test_notify_team_posts_to_the_workspace_webhook(
    context: ToolContext, webhook_receiver: WebhookReceiver
) -> None:
    context.workspace.team_webhook_url = webhook_receiver.url
    output = run(
        "notify_team", {"message": "Customer threatens legal action", "urgency": "critical"}, context
    )
    assert output == {"delivered": True, "status_code": 200}
    assert len(webhook_receiver.requests) == 1
    assert webhook_receiver.requests[0]["text"] == "[CRITICAL] Customer threatens legal action"
    assert webhook_receiver.requests[0]["task_id"] == str(context.task.id)


def test_notify_team_reports_delivery_failures(
    context: ToolContext, webhook_receiver: WebhookReceiver
) -> None:
    with pytest.raises(ToolExecutionError, match="No team webhook"):
        run("notify_team", {"message": "Anyone there?", "urgency": "high"}, context)

    context.workspace.team_webhook_url = webhook_receiver.url
    webhook_receiver.status_code = 500
    with pytest.raises(ToolExecutionError, match="HTTP 500"):
        run("notify_team", {"message": "Anyone there?", "urgency": "high"}, context)


def test_notify_team_tool_requires_approval() -> None:
    tool = get_tool("notify_team")
    assert tool is not None and tool.requires_approval


@pytest.mark.parametrize(
    "url", ["http://hooks.example.com/x", "https://127.0.0.1/x", "https://10.0.0.5/x", "ftp://example.com"]
)
def test_production_webhook_guard_blocks_unsafe_destinations(url: str) -> None:
    strict = get_settings().model_copy(update={"allow_private_webhook_hosts": False})
    with pytest.raises(WebhookDeliveryError):
        check_destination(url, strict)
