"""The agent loop with a scripted provider: what it records, what it sends back, how it stops."""

import json
import uuid
from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.agents.orchestration.runner import AgentRunner
from app.api.deps import get_task_dispatcher
from app.core.config import get_settings
from app.main import app
from app.models import SupportIssue, Task
from app.models.enums import TaskStatus
from app.repositories.tasks import TaskRepository
from app.workers.task_worker import INTERRUPTED_MESSAGE, fail_interrupted_tasks, process_task
from tests.conftest import Account, CreateAgent, RegisterAccount, WebhookReceiver
from tests.scripted_provider import AgentProviderError, AgentTurn, ScriptedProvider, call

TASK_INPUT = "From: Ana Diaz\nMy invoice shows the wrong amount."
LOG_ARGS = {
    "title": "Wrong invoice amount",
    "summary": "Ana's invoice shows the wrong amount.",
    "category": "billing",
    "urgency": "normal",
    "customer_name": "Ana Diaz",
}

UseProvider = Callable[[ScriptedProvider], ScriptedProvider]


@pytest.fixture
def use_provider() -> UseProvider:
    """Route background runs through the given scripted provider."""

    def install(provider: ScriptedProvider) -> ScriptedProvider:
        app.dependency_overrides[get_task_dispatcher] = lambda: (
            lambda task_id: process_task(task_id, provider)
        )
        return provider

    return install


def run_task(client: TestClient, account: Account, agent_id: str) -> dict[str, Any]:
    response = client.post(
        account.url("/tasks"),
        headers=account.headers,
        json={"agent_id": agent_id, "title": "Billing inbox", "input": TASK_INPUT},
    )
    assert response.status_code == 202, response.text
    task: dict[str, Any] = client.get(
        account.url(f"/tasks/{response.json()['id']}"), headers=account.headers
    ).json()
    return task


def step_errors(task: dict[str, Any]) -> list[str | None]:
    return [s["error"] for s in task["steps"] if s["kind"] == "tool_call"]


def test_successful_tool_result_is_fed_back_to_the_agent(
    client: TestClient,
    db: Session,
    register: RegisterAccount,
    create_agent: CreateAgent,
    use_provider: UseProvider,
) -> None:
    owner = register()
    agent = create_agent(owner, tools=["log_issue"])
    provider = use_provider(
        ScriptedProvider(
            AgentTurn("Logging it.", (call("log_issue", LOG_ARGS, "c1"),)),
            AgentTurn("Logged one billing issue."),
        )
    )

    task = run_task(client, owner, agent["id"])

    assert task["status"] == "completed"
    assert task["result"] == "Logged one billing issue."
    assert (task["provider"], task["model"]) == ("scripted", "scripted-v1")
    assert [s["kind"] for s in task["steps"]] == ["assistant_message", "tool_call", "assistant_message"]
    assert provider.offered_tools == [["log_issue"], ["log_issue"]]

    first, second = provider.received
    assert [m.role for m in first] == ["system", "user"]
    assert agent["instructions"] in (first[0].content or "")
    assert TASK_INPUT in (first[1].content or "")
    assert [m.role for m in second] == ["system", "user", "assistant", "tool"]
    assert second[2].tool_calls[0].name == "log_issue"
    assert second[3].tool_call_id == "c1"
    issue_id = json.loads(second[3].content or "{}")["issue_id"]
    assert task["steps"][1]["output"]["issue_id"] == issue_id
    issue = db.get(SupportIssue, uuid.UUID(issue_id))
    assert issue is not None
    assert (issue.title, issue.customer_name, str(issue.task_id)) == (
        "Wrong invoice amount",
        "Ana Diaz",
        task["id"],
    )


@pytest.mark.parametrize(
    ("bad_call", "expected_error"),
    [
        (call("notify_team", {"message": "hi", "urgency": "low"}, "c1"), "not allowed for this agent"),
        (call("made_up_tool", {}, "c1"), "not allowed for this agent"),
        (call("log_issue", None, "c1"), "not valid JSON"),
        (call("log_issue", {**LOG_ARGS, "urgency": "whenever"}, "c1"), "Invalid arguments. urgency"),
    ],
)
def test_bad_tool_calls_fail_the_step_and_the_agent_sees_the_error(
    client: TestClient,
    register: RegisterAccount,
    create_agent: CreateAgent,
    use_provider: UseProvider,
    bad_call: Any,
    expected_error: str,
) -> None:
    owner = register()
    agent = create_agent(owner, tools=["log_issue"])
    provider = use_provider(
        ScriptedProvider(AgentTurn("Trying.", (bad_call,)), AgentTurn("Could not record the issue."))
    )

    task = run_task(client, owner, agent["id"])

    assert task["status"] == "completed"
    tool_step = task["steps"][1]
    assert tool_step["status"] == "failed"
    assert expected_error in tool_step["error"]
    fed_back = json.loads(provider.received[1][-1].content or "{}")
    assert expected_error in fed_back["error"]
    assert client.get(owner.url("/approvals"), headers=owner.headers).json()["total"] == 0


def test_provider_error_fails_the_task_with_its_message(
    client: TestClient, register: RegisterAccount, create_agent: CreateAgent, use_provider: UseProvider
) -> None:
    owner = register()
    use_provider(ScriptedProvider(AgentProviderError("The AI provider is unavailable.")))

    task = run_task(client, owner, create_agent(owner)["id"])

    assert task["status"] == "failed"
    assert task["error"] == "The AI provider is unavailable."
    assert task["finished_at"] is not None


def test_empty_final_message_fails_the_task(
    client: TestClient, register: RegisterAccount, create_agent: CreateAgent, use_provider: UseProvider
) -> None:
    owner = register()
    use_provider(ScriptedProvider(AgentTurn("   ")))

    task = run_task(client, owner, create_agent(owner)["id"])

    assert task["status"] == "failed"
    assert task["error"] == "The agent finished without a summary."


def test_unexpected_provider_crash_fails_the_task_without_leaking_details(
    client: TestClient, register: RegisterAccount, create_agent: CreateAgent, use_provider: UseProvider
) -> None:
    owner = register()
    use_provider(ScriptedProvider(RuntimeError("secret internals")))

    task = run_task(client, owner, create_agent(owner)["id"])

    assert task["status"] == "failed"
    assert "secret" not in task["error"]


def test_step_limit_stops_a_looping_agent(
    client: TestClient, db: Session, register: RegisterAccount, create_agent: CreateAgent
) -> None:
    owner = register()
    agent = create_agent(owner, tools=["search_issues"])
    app.dependency_overrides[get_task_dispatcher] = lambda: lambda task_id: None
    task_id = run_task(client, owner, agent["id"])["id"]
    search = AgentTurn("Searching again.", (call("search_issues", {"query": "invoice"}),))
    provider = ScriptedProvider(*[search] * 3)
    settings = get_settings().model_copy(update={"max_agent_steps": 3})

    assert TaskRepository(db).claim(uuid.UUID(task_id))
    task = db.get(Task, uuid.UUID(task_id))
    assert task is not None
    AgentRunner(db, settings, provider).run(task)

    db.refresh(task)
    assert task.status == TaskStatus.FAILED
    assert task.error == "The agent reached the limit of 3 steps."
    assert len(provider.received) == 3


def test_mixed_turn_runs_safe_calls_and_holds_the_protected_one(
    client: TestClient,
    register: RegisterAccount,
    create_agent: CreateAgent,
    use_provider: UseProvider,
    webhook_receiver: WebhookReceiver,
) -> None:
    owner = register()
    client.patch(owner.url(), headers=owner.headers, json={"team_webhook_url": webhook_receiver.url})
    agent = create_agent(owner)
    alert = {"message": "Invoice error for Ana Diaz", "urgency": "high"}
    provider = use_provider(
        ScriptedProvider(
            AgentTurn(
                "Logging and alerting.", (call("log_issue", LOG_ARGS, "c1"), call("notify_team", alert, "c2"))
            ),
            AgentTurn("Logged and alerted the team."),
        )
    )

    task = run_task(client, owner, agent["id"])

    assert task["status"] == "awaiting_approval"
    assert [s["status"] for s in task["steps"][1:]] == ["succeeded", "awaiting_approval"]
    assert webhook_receiver.requests == []
    approval = client.get(owner.url("/approvals"), headers=owner.headers).json()["items"][0]

    decided = client.post(
        owner.url(f"/approvals/{approval['id']}/decision"),
        headers=owner.headers,
        json={"decision": "approve"},
    )
    assert decided.status_code == 200, decided.text

    task = client.get(owner.url(f"/tasks/{task['id']}"), headers=owner.headers).json()
    assert task["status"] == "completed"
    assert task["steps"][2]["status"] == "succeeded"
    assert webhook_receiver.requests[0]["text"] == "[HIGH] Invoice error for Ana Diaz"
    resumed_transcript = provider.received[1]
    assert [m.tool_call_id for m in resumed_transcript if m.role == "tool"] == ["c1", "c2"]


def test_failed_delivery_after_approval_is_reported_to_the_agent(
    client: TestClient,
    register: RegisterAccount,
    create_agent: CreateAgent,
    use_provider: UseProvider,
    webhook_receiver: WebhookReceiver,
) -> None:
    owner = register()
    client.patch(owner.url(), headers=owner.headers, json={"team_webhook_url": webhook_receiver.url})
    webhook_receiver.status_code = 500
    agent = create_agent(owner, tools=["notify_team"])
    provider = use_provider(
        ScriptedProvider(
            AgentTurn(
                "Alerting.", (call("notify_team", {"message": "Outage", "urgency": "critical"}, "c1"),)
            ),
            AgentTurn("The alert could not be delivered."),
        )
    )
    task = run_task(client, owner, agent["id"])
    approval = client.get(owner.url("/approvals"), headers=owner.headers).json()["items"][0]

    client.post(
        owner.url(f"/approvals/{approval['id']}/decision"),
        headers=owner.headers,
        json={"decision": "approve"},
    )

    task = client.get(owner.url(f"/tasks/{task['id']}"), headers=owner.headers).json()
    assert task["status"] == "completed"
    assert task["steps"][1]["status"] == "failed"
    assert "500" in task["steps"][1]["error"]
    assert "500" in json.loads(provider.received[1][-1].content or "{}")["error"]


def test_interrupted_runs_are_marked_failed_on_startup(
    client: TestClient, db: Session, register: RegisterAccount, create_agent: CreateAgent
) -> None:
    owner = register()
    agent = create_agent(owner)
    app.dependency_overrides[get_task_dispatcher] = lambda: lambda task_id: None
    queued_id = run_task(client, owner, agent["id"])["id"]
    running_id = run_task(client, owner, agent["id"])["id"]
    assert TaskRepository(db).claim(uuid.UUID(running_id))
    db.commit()

    fail_interrupted_tasks()

    for task_id in (queued_id, running_id):
        task = client.get(owner.url(f"/tasks/{task_id}"), headers=owner.headers).json()
        assert task["status"] == "failed"
        assert task["error"] == INTERRUPTED_MESSAGE
