"""The offline triage planner and its keyword rules, driven without a database."""

import json
from collections.abc import Callable
from typing import Any

from app.agents.prompts import build_task_message
from app.agents.providers.base import ToolCallRequest, ToolSpec, TranscriptMessage
from app.agents.providers.offline_planner import OFFLINE_SUMMARY_PREFIX, OfflineTriagePlanner
from app.agents.providers.triage_rules import read_complaint, split_complaints
from app.agents.tools.registry import all_tools

Responder = Callable[[ToolCallRequest], dict[str, Any]]

ALL_SPECS = [ToolSpec(t.name, t.description, t.parameters_schema()) for t in all_tools()]


def drive(
    task_input: str, respond: Responder, specs: list[ToolSpec] = ALL_SPECS
) -> tuple[list[ToolCallRequest], str]:
    """Play the planner against `respond` until it writes its summary."""
    planner = OfflineTriagePlanner()
    messages = [
        TranscriptMessage("system", "Triage support mail."),
        TranscriptMessage("user", build_task_message("Inbox", task_input)),
    ]
    calls: list[ToolCallRequest] = []
    for _ in range(50):
        turn = planner.next_turn(messages, specs)
        if not turn.tool_calls:
            return calls, turn.content or ""
        (tool_call,) = turn.tool_calls
        calls.append(tool_call)
        messages.append(TranscriptMessage("assistant", turn.content, tool_calls=(tool_call,)))
        messages.append(TranscriptMessage("tool", json.dumps(respond(tool_call)), tool_call_id=tool_call.id))
    raise AssertionError("The planner did not finish")


def fresh_workspace(tool_call: ToolCallRequest) -> dict[str, Any]:
    """Answers as a workspace with no existing issues would."""
    return {
        "search_issues": {"matches": []},
        "log_issue": {"issue_id": f"issue-for-{tool_call.id}", "title": "t", "urgency": "low"},
        "create_follow_up": {"follow_up_id": "f1", "title": "t", "due_date": "2026-12-08"},
        "notify_team": {"delivered": True, "status_code": 200},
    }[tool_call.name]


def test_complaints_are_split_and_classified() -> None:
    text = """From: Maria Lopez
I was charged twice and I will file a chargeback.

- My parcel never arrived, this is urgent
- Just a question about my account settings"""

    complaints = [read_complaint(part) for part in split_complaints(text)]

    assert [(c.customer_name, c.category, c.urgency) for c in complaints] == [
        ("Maria Lopez", "billing", "critical"),
        (None, "delivery", "high"),
        (None, "account", "low"),
    ]
    assert complaints[0].title == "I was charged twice and I will file a chargeback."


def test_unclassified_text_falls_back_to_other_and_normal() -> None:
    complaint = read_complaint("The colour on the website looks odd.")

    assert (complaint.category, complaint.urgency) == ("other", "normal")


def test_critical_complaint_is_logged_followed_up_and_escalated() -> None:
    calls, summary = drive(
        "From: Maria Lopez\nI was charged twice. I will contact my lawyer.", fresh_workspace
    )

    assert [c.name for c in calls] == ["search_issues", "log_issue", "create_follow_up", "notify_team"]
    assert calls[0].arguments == {"query": "Maria Lopez"}
    follow_up = calls[2].arguments or {}
    assert (follow_up["priority"], follow_up["due_in_days"], follow_up["issue_id"]) == (
        "critical",
        0,
        "issue-for-offline_call_2",
    )
    assert summary.startswith(OFFLINE_SUMMARY_PREFIX)
    assert "Triaged 1 complaint(s); 1 need a fast response." in summary
    assert "logged as a new issue; follow-up created; team alerted" in summary


def test_low_urgency_complaint_is_only_logged() -> None:
    calls, summary = drive("Just a question: can I get paper invoices?", fresh_workspace)

    assert [c.name for c in calls] == ["log_issue"]
    assert "0 need a fast response" in summary


def test_existing_issue_from_the_same_customer_is_reused() -> None:
    def existing(tool_call: ToolCallRequest) -> dict[str, Any]:
        if tool_call.name == "search_issues":
            match = {
                "issue_id": "known-1",
                "title": "Double charge",
                "customer_name": "maria lopez",
                "urgency": "high",
                "category": "billing",
            }
            return {"matches": [match]}
        return fresh_workspace(tool_call)

    calls, summary = drive("From: Maria Lopez\nI was charged twice, this is urgent.", existing)

    assert [c.name for c in calls] == ["search_issues", "create_follow_up"]
    assert (calls[1].arguments or {})["issue_id"] == "known-1"
    assert 'matches open issue "Double charge"' in summary


def test_rejected_and_failed_actions_are_reported_in_the_summary() -> None:
    def team_rejects(tool_call: ToolCallRequest) -> dict[str, Any]:
        if tool_call.name == "notify_team":
            return {"rejected": True, "reviewer_comment": "Not now"}
        if tool_call.name == "create_follow_up":
            return {"error": "Database unavailable"}
        return fresh_workspace(tool_call)

    _, summary = drive("From: Sam Lee\nThis is fraud, I never ordered this.", team_rejects)

    assert "the follow-up failed: Database unavailable" in summary
    assert "the team alert was rejected by a reviewer" in summary


def test_only_offered_tools_are_called() -> None:
    log_only = [spec for spec in ALL_SPECS if spec.name == "log_issue"]

    calls, _ = drive(
        "From: Maria Lopez\nI will contact my lawyer about this charge.", fresh_workspace, log_only
    )

    assert [c.name for c in calls] == ["log_issue"]


def test_input_without_complaints_gets_an_honest_summary() -> None:
    calls, summary = drive("   ", fresh_workspace)

    assert calls == []
    assert summary == f"{OFFLINE_SUMMARY_PREFIX}\nNo customer complaints were found in the task input."
