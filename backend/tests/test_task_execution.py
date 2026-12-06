"""The customer-support workflow through the API, using the offline triage planner."""

from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.providers.offline_planner import OFFLINE_SUMMARY_PREFIX
from app.models import FollowUp, SupportIssue
from tests.conftest import Account, CreateAgent, RegisterAccount, WebhookReceiver, error_code

INBOX = """From: Maria Lopez
I was charged twice for order 1042 and nobody answers my emails. I will file a chargeback with my bank.

From: Tom Reed
My parcel is still not delivered after two weeks. This is urgent.

From: Priya Shah
Just a question: can I change the email address on my account?"""


def submit(
    client: TestClient,
    account: Account,
    agent_id: str,
    task_input: str = INBOX,
    *,
    workspace: Account | None = None,
) -> dict[str, Any]:
    """Submit a task as `account` into `workspace`'s workspace (its own by default)."""
    workspace = workspace or account
    response = client.post(
        workspace.url("/tasks"),
        headers=account.headers,
        json={"agent_id": agent_id, "title": "Morning inbox", "input": task_input},
    )
    assert response.status_code == 202, response.text
    task: dict[str, Any] = client.get(
        workspace.url(f"/tasks/{response.json()['id']}"), headers=account.headers
    ).json()
    return task


def tool_steps(task: dict[str, Any]) -> list[tuple[str, str]]:
    return [(s["tool_name"], s["status"]) for s in task["steps"] if s["kind"] == "tool_call"]


def test_run_pauses_for_approval_then_completes_after_approve(
    client: TestClient,
    db: Session,
    register: RegisterAccount,
    create_agent: CreateAgent,
    webhook_receiver: WebhookReceiver,
) -> None:
    owner = register()
    client.patch(owner.url(), headers=owner.headers, json={"team_webhook_url": webhook_receiver.url})
    agent = create_agent(owner)

    task = submit(client, owner, agent["id"])
    assert task["status"] == "awaiting_approval"
    assert task["provider"] == "offline"
    assert tool_steps(task) == [
        ("search_issues", "succeeded"),
        ("log_issue", "succeeded"),
        ("create_follow_up", "succeeded"),
        ("notify_team", "awaiting_approval"),
    ]
    assert webhook_receiver.requests == []

    pending = client.get(owner.url("/approvals?status=pending"), headers=owner.headers).json()
    assert pending["total"] == 1
    approval = pending["items"][0]
    assert approval["step"]["tool_name"] == "notify_team"
    assert approval["task"]["id"] == task["id"]

    decided = client.post(
        owner.url(f"/approvals/{approval['id']}/decision"),
        headers=owner.headers,
        json={"decision": "approve", "comment": "Chargeback risk, alert billing"},
    )
    assert decided.status_code == 200
    assert decided.json()["status"] == "approved"
    assert decided.json()["decided_by"]["full_name"].startswith("Test User")

    final = client.get(owner.url(f"/tasks/{task['id']}"), headers=owner.headers).json()
    assert final["status"] == "completed"
    assert final["result"].startswith(OFFLINE_SUMMARY_PREFIX)
    assert "Triaged 3 complaint(s); 2 need a fast response." in final["result"]
    notify_step = next(s for s in final["steps"] if s["tool_name"] == "notify_team")
    assert notify_step["status"] == "succeeded"
    assert notify_step["approval"]["status"] == "approved"

    # The tools really ran: one webhook delivery and the records in the database.
    assert len(webhook_receiver.requests) == 1
    assert "charged twice" in webhook_receiver.requests[0]["text"]
    issues = {i.customer_name: i for i in db.scalars(select(SupportIssue))}
    assert {name: (i.category, i.urgency) for name, i in issues.items()} == {
        "Maria Lopez": ("billing", "critical"),
        "Tom Reed": ("delivery", "high"),
        "Priya Shah": ("account", "low"),
    }
    follow_ups = db.scalars(select(FollowUp)).all()
    assert sorted(f.priority for f in follow_ups) == ["critical", "high"]
    assert all(str(f.task_id) == task["id"] for f in follow_ups)


def test_rejected_action_is_not_performed_and_the_run_continues(
    client: TestClient,
    register: RegisterAccount,
    create_agent: CreateAgent,
    webhook_receiver: WebhookReceiver,
) -> None:
    owner = register()
    client.patch(owner.url(), headers=owner.headers, json={"team_webhook_url": webhook_receiver.url})
    task = submit(client, owner, create_agent(owner)["id"])
    approval = client.get(owner.url("/approvals"), headers=owner.headers).json()["items"][0]

    client.post(
        owner.url(f"/approvals/{approval['id']}/decision"),
        headers=owner.headers,
        json={"decision": "reject", "comment": "Handle it by phone instead"},
    )
    final = client.get(owner.url(f"/tasks/{task['id']}"), headers=owner.headers).json()
    assert final["status"] == "completed"
    notify_step = next(s for s in final["steps"] if s["tool_name"] == "notify_team")
    assert notify_step["status"] == "rejected"
    assert notify_step["output"] == {"rejected": True, "reviewer_comment": "Handle it by phone instead"}
    assert "the team alert was rejected by a reviewer" in final["result"]
    assert webhook_receiver.requests == []


def test_agent_only_uses_its_allowed_tools(
    client: TestClient, register: RegisterAccount, create_agent: CreateAgent
) -> None:
    owner = register()
    agent = create_agent(owner, tools=["log_issue"])
    task = submit(client, owner, agent["id"])
    assert task["status"] == "completed"
    assert {name for name, _ in tool_steps(task)} == {"log_issue"}
    assert client.get(owner.url("/approvals"), headers=owner.headers).json()["total"] == 0


def test_approvals_need_a_manager_and_one_decision(
    client: TestClient, register: RegisterAccount, create_agent: CreateAgent
) -> None:
    owner, member = register(), register(email="member@example.com")
    client.post(owner.url("/members"), headers=owner.headers, json={"email": "member@example.com"})
    submit(client, member, create_agent(owner)["id"], workspace=owner)
    approval_id = client.get(owner.url("/approvals"), headers=member.headers).json()["items"][0]["id"]
    decision_url = owner.url(f"/approvals/{approval_id}/decision")

    by_member = client.post(decision_url, headers=member.headers, json={"decision": "approve"})
    assert by_member.status_code == 403
    assert client.post(decision_url, headers=owner.headers, json={"decision": "reject"}).status_code == 200
    again = client.post(decision_url, headers=owner.headers, json={"decision": "approve"})
    assert again.status_code == 409
    assert error_code(again) == "already_decided"


def test_cancelling_a_waiting_task_cancels_its_approval(
    client: TestClient, register: RegisterAccount, create_agent: CreateAgent
) -> None:
    owner = register()
    task = submit(client, owner, create_agent(owner)["id"])
    cancelled = client.post(owner.url(f"/tasks/{task['id']}/cancel"), headers=owner.headers)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    approval = client.get(owner.url("/approvals"), headers=owner.headers).json()["items"][0]
    assert approval["status"] == "cancelled"
    decide = client.post(
        owner.url(f"/approvals/{approval['id']}/decision"),
        headers=owner.headers,
        json={"decision": "approve"},
    )
    assert decide.status_code == 409
    second_cancel = client.post(owner.url(f"/tasks/{task['id']}/cancel"), headers=owner.headers)
    assert error_code(second_cancel) == "task_not_cancellable"


def test_rerun_creates_a_new_task_with_the_same_input(
    client: TestClient, register: RegisterAccount, create_agent: CreateAgent
) -> None:
    owner = register()
    agent = create_agent(owner, tools=["log_issue"])
    first = submit(client, owner, agent["id"], "From: Ana\nMy invoice is wrong.")
    rerun = client.post(owner.url(f"/tasks/{first['id']}/rerun"), headers=owner.headers)
    assert rerun.status_code == 202
    assert rerun.json()["id"] != first["id"]
    history = client.get(owner.url(f"/tasks?agent_id={agent['id']}"), headers=owner.headers).json()
    assert history["total"] == 2
    assert {t["status"] for t in history["items"]} == {"completed"}


def test_archived_agents_and_oversized_input_are_refused(
    client: TestClient, register: RegisterAccount, create_agent: CreateAgent
) -> None:
    owner = register()
    agent = create_agent(owner)
    too_long = client.post(
        owner.url("/tasks"),
        headers=owner.headers,
        json={"agent_id": agent["id"], "title": "Huge", "input": "x" * 20_001},
    )
    assert too_long.status_code == 422
    client.patch(owner.url(f"/agents/{agent['id']}"), headers=owner.headers, json={"is_active": False})
    archived = client.post(
        owner.url("/tasks"),
        headers=owner.headers,
        json={"agent_id": agent["id"], "title": "Late", "input": "Hi"},
    )
    assert archived.status_code == 409
    assert error_code(archived) == "agent_archived"


def test_tasks_and_approvals_are_isolated_between_workspaces(
    client: TestClient, register: RegisterAccount, create_agent: CreateAgent
) -> None:
    ana, ben = register(), register()
    task = submit(client, ana, create_agent(ana)["id"])
    approval_id = client.get(ana.url("/approvals"), headers=ana.headers).json()["items"][0]["id"]
    ben_agent = create_agent(ben)

    assert client.get(ana.url(f"/tasks/{task['id']}"), headers=ben.headers).status_code == 404
    assert client.get(ben.url(f"/tasks/{task['id']}"), headers=ben.headers).status_code == 404
    assert client.post(ben.url(f"/tasks/{task['id']}/cancel"), headers=ben.headers).status_code == 404
    stolen_decision = client.post(
        ben.url(f"/approvals/{approval_id}/decision"), headers=ben.headers, json={"decision": "approve"}
    )
    assert stolen_decision.status_code == 404
    assert client.get(ben.url("/tasks"), headers=ben.headers).json()["total"] == 0
    foreign_agent = client.post(
        ana.url("/tasks"),
        headers=ana.headers,
        json={"agent_id": ben_agent["id"], "title": "Not mine", "input": "Hello"},
    )
    assert foreign_agent.status_code == 404


def test_task_list_filters_by_status(
    client: TestClient, register: RegisterAccount, create_agent: CreateAgent
) -> None:
    owner = register()
    submit(client, owner, create_agent(owner)["id"])
    submit(client, owner, create_agent(owner, name="Logger", tools=["log_issue"])["id"])
    waiting = client.get(owner.url("/tasks?status=awaiting_approval"), headers=owner.headers).json()
    done = client.get(owner.url("/tasks?status=completed"), headers=owner.headers).json()
    assert (waiting["total"], done["total"]) == (1, 1)
    assert client.get(owner.url("/tasks?status=bogus"), headers=owner.headers).status_code == 422
