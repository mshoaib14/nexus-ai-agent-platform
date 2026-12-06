"""Issues, follow-ups and the dashboard, filled by a real offline triage run."""

import uuid
from datetime import date, timedelta
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import FollowUp
from tests.conftest import Account, CreateAgent, RegisterAccount, error_code
from tests.test_task_execution import submit


def triage_inbox(client: TestClient, account: Account, create_agent: CreateAgent) -> dict[str, Any]:
    """Run the three-complaint inbox to the end, rejecting the team alert it asks for."""
    task = submit(client, account, create_agent(account)["id"])
    (approval,) = items(client, account, "/approvals?status=pending")
    decided = client.post(
        account.url(f"/approvals/{approval['id']}/decision"),
        headers=account.headers,
        json={"decision": "reject", "comment": "Handled by phone"},
    )
    assert decided.status_code == 200, decided.text
    finished: dict[str, Any] = client.get(account.url(f"/tasks/{task['id']}"), headers=account.headers).json()
    assert finished["status"] == "completed", finished
    return finished


def items(client: TestClient, account: Account, path: str) -> list[dict[str, Any]]:
    response = client.get(account.url(path), headers=account.headers)
    assert response.status_code == 200, response.text
    result: list[dict[str, Any]] = response.json()["items"]
    return result


def test_issues_can_be_filtered_resolved_and_reopened(
    client: TestClient, register: RegisterAccount, create_agent: CreateAgent
) -> None:
    owner = register()
    task = triage_inbox(client, owner, create_agent)

    issues = items(client, owner, "/issues")
    assert sorted((i["customer_name"], i["urgency"], i["category"]) for i in issues) == [
        ("Maria Lopez", "critical", "billing"),
        ("Priya Shah", "low", "account"),
        ("Tom Reed", "high", "delivery"),
    ]
    assert {i["task_id"] for i in issues} == {task["id"]}
    critical = items(client, owner, "/issues?urgency=critical")
    assert [i["customer_name"] for i in critical] == ["Maria Lopez"]

    resolved = client.patch(
        owner.url(f"/issues/{critical[0]['id']}"), headers=owner.headers, json={"status": "resolved"}
    )
    assert resolved.status_code == 200
    assert resolved.json()["status"] == "resolved"
    assert len(items(client, owner, "/issues?status=open")) == 2
    assert [i["id"] for i in items(client, owner, "/issues?status=resolved")] == [critical[0]["id"]]

    reopened = client.patch(
        owner.url(f"/issues/{critical[0]['id']}"), headers=owner.headers, json={"status": "open"}
    )
    assert reopened.json()["status"] == "open"
    fetched = client.get(owner.url(f"/issues/{critical[0]['id']}"), headers=owner.headers)
    assert fetched.json()["title"] == critical[0]["title"]


def test_follow_ups_are_ordered_by_due_date_and_can_be_completed(
    client: TestClient, register: RegisterAccount, create_agent: CreateAgent
) -> None:
    owner = register()
    triage_inbox(client, owner, create_agent)

    follow_ups = items(client, owner, "/follow-ups")
    assert [f["priority"] for f in follow_ups] == ["critical", "high"]
    assert follow_ups[0]["due_date"] < follow_ups[1]["due_date"]
    assert follow_ups[0]["issue"]["title"].startswith("I was charged twice")

    done = client.patch(
        owner.url(f"/follow-ups/{follow_ups[0]['id']}"), headers=owner.headers, json={"status": "done"}
    )
    assert done.status_code == 200
    assert done.json()["status"] == "done"
    assert [f["id"] for f in items(client, owner, "/follow-ups?status=open")] == [follow_ups[1]["id"]]


def test_dashboard_counts_real_work(
    client: TestClient, db: Session, register: RegisterAccount, create_agent: CreateAgent
) -> None:
    owner = register()
    first = triage_inbox(client, owner, create_agent)
    # The same inbox again: known issues are reused, and the run waits on a new alert.
    second = submit(client, owner, items(client, owner, "/agents")[0]["id"])
    assert second["status"] == "awaiting_approval"
    high_follow_up = next(f for f in items(client, owner, "/follow-ups") if f["priority"] == "high")
    stored = db.get(FollowUp, uuid.UUID(high_follow_up["id"]))
    assert stored is not None
    stored.due_date = date.today() - timedelta(days=2)
    db.commit()

    overdue_flags = {f["id"]: f["is_overdue"] for f in items(client, owner, "/follow-ups")}
    assert [fid for fid, overdue in overdue_flags.items() if overdue] == [high_follow_up["id"]]

    response = client.get(owner.url("/dashboard"), headers=owner.headers)

    assert response.status_code == 200
    dashboard = response.json()
    assert dashboard["period_days"] == 30
    assert dashboard["tasks_by_status"] == {
        "queued": 0,
        "running": 0,
        "awaiting_approval": 1,
        "completed": 1,
        "failed": 0,
        "cancelled": 0,
    }
    assert dashboard["pending_approvals"] == 1
    assert dashboard["open_issues_by_urgency"] == {"low": 1, "normal": 0, "high": 1, "critical": 1}
    # Two follow-ups from the first run, plus the critical one the second run created before pausing.
    assert dashboard["follow_ups"] == {"open": 3, "overdue": 1}
    assert dashboard["active_agents"] == 1
    assert [t["id"] for t in dashboard["recent_tasks"]] == [second["id"], first["id"]]


def test_empty_workspace_dashboard_is_all_zeros(client: TestClient, register: RegisterAccount) -> None:
    owner = register()

    dashboard = client.get(owner.url("/dashboard"), headers=owner.headers).json()

    assert set(dashboard["tasks_by_status"].values()) == {0}
    assert set(dashboard["open_issues_by_urgency"].values()) == {0}
    assert dashboard["follow_ups"] == {"open": 0, "overdue": 0}
    assert (dashboard["pending_approvals"], dashboard["active_agents"], dashboard["recent_tasks"]) == (
        0,
        0,
        [],
    )


def test_support_records_are_private_to_their_workspace(
    client: TestClient, register: RegisterAccount, create_agent: CreateAgent
) -> None:
    owner = register()
    outsider = register()
    triage_inbox(client, owner, create_agent)
    issue_id = items(client, owner, "/issues")[0]["id"]
    follow_up_id = items(client, owner, "/follow-ups")[0]["id"]

    assert items(client, outsider, "/issues") == []
    assert items(client, outsider, "/follow-ups") == []
    assert client.get(outsider.url("/dashboard"), headers=outsider.headers).json()["follow_ups"]["open"] == 0
    for path in (f"/issues/{issue_id}", f"/follow-ups/{follow_up_id}"):
        response = client.patch(outsider.url(path), headers=outsider.headers, json={"status": "open"})
        assert response.status_code == 404
    foreign = client.get(f"/api/v1/workspaces/{owner.workspace_id}/issues", headers=outsider.headers)
    assert error_code(foreign) == "not_found"


def test_status_values_are_validated(
    client: TestClient, register: RegisterAccount, create_agent: CreateAgent
) -> None:
    owner = register()
    triage_inbox(client, owner, create_agent)
    issue_id = items(client, owner, "/issues")[0]["id"]

    response = client.patch(owner.url(f"/issues/{issue_id}"), headers=owner.headers, json={"status": "done"})

    assert response.status_code == 422
    assert client.get(owner.url("/issues?urgency=extreme"), headers=owner.headers).status_code == 422
