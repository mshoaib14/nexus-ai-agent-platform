"""A deterministic, rule-based stand-in for a language model.

It lets Nexus run without an AI provider key. Complaints are classified with keyword rules
(see triage_rules); the tools it calls run for real. Every summary it writes starts with
OFFLINE_SUMMARY_PREFIX so its output is never mistaken for a model's.

The plan is a generator. Each turn replays the tool results recorded so far into a fresh
generator, so a run can stop for an approval and resume later from the database alone.
"""

import json
from collections.abc import Generator, Sequence
from typing import Any

from app.agents.prompts import extract_task_input
from app.agents.providers.base import AgentProvider, AgentTurn, ToolCallRequest, ToolSpec, TranscriptMessage
from app.agents.providers.triage_rules import Complaint, read_complaint, split_complaints
from app.models.enums import Urgency

OFFLINE_SUMMARY_PREFIX = "[Offline triage planner: rule-based, no language model]"

ToolResult = dict[str, Any]
PlannedCall = tuple[str, dict[str, Any]]
Plan = Generator[PlannedCall, ToolResult, list[str]]

_FOLLOW_UP_DUE_IN_DAYS = {Urgency.CRITICAL: 0, Urgency.HIGH: 1}
_STEP_NOTES = {
    "search_issues": "Checking for an existing open issue",
    "log_issue": "Logging the issue",
    "create_follow_up": "Creating a follow-up for the team",
    "notify_team": "Alerting the team channel",
}


def _outcome(result: ToolResult, action: str, success: str) -> str:
    if result.get("rejected"):
        return f"{action} was rejected by a reviewer"
    if "error" in result:
        return f"{action} failed: {result['error']}"
    return success


def _find_duplicate(complaint: Complaint, result: ToolResult) -> ToolResult | None:
    if not complaint.customer_name:
        return None
    for match in result.get("matches", []):
        same_customer = (match.get("customer_name") or "").lower() == complaint.customer_name.lower()
        if same_customer and match.get("category") == complaint.category:
            return dict(match)
    return None


def _triage(complaint: Complaint, allowed: frozenset[str]) -> Generator[PlannedCall, ToolResult, str]:
    notes: list[str] = []
    issue_id: str | None = None
    if complaint.customer_name and "search_issues" in allowed:
        duplicate = _find_duplicate(complaint, (yield ("search_issues", {"query": complaint.customer_name})))
        if duplicate:
            issue_id = duplicate["issue_id"]
            notes.append(f'matches open issue "{duplicate["title"]}"')
    if issue_id is None and "log_issue" in allowed:
        result = yield (
            "log_issue",
            {
                "title": complaint.title,
                "summary": complaint.summary,
                "category": complaint.category,
                "urgency": complaint.urgency,
                "customer_name": complaint.customer_name,
            },
        )
        issue_id = result.get("issue_id")
        notes.append(_outcome(result, "logging the issue", "logged as a new issue"))
    due_in_days = _FOLLOW_UP_DUE_IN_DAYS.get(complaint.urgency)
    if due_in_days is not None and "create_follow_up" in allowed:
        who = complaint.customer_name or "the customer"
        arguments = {
            "title": f"Reply to {who}: {complaint.title}"[:200],
            "priority": complaint.urgency,
            "issue_id": issue_id,
            "due_in_days": due_in_days,
        }
        notes.append(_outcome((yield ("create_follow_up", arguments)), "the follow-up", "follow-up created"))
    if complaint.urgency == Urgency.CRITICAL and "notify_team" in allowed:
        message = f"{complaint.title} (customer: {complaint.customer_name or 'unknown'})"
        arguments = {"message": message, "urgency": Urgency.CRITICAL, "issue_id": issue_id}
        notes.append(_outcome((yield ("notify_team", arguments)), "the team alert", "team alerted"))
    customer = f" ({complaint.customer_name})" if complaint.customer_name else ""
    actions = "; ".join(notes) or "no tools available to record it"
    return f"- {complaint.urgency.upper()} {complaint.category}: {complaint.title}{customer}: {actions}"


def _plan(complaints: list[Complaint], allowed: frozenset[str]) -> Plan:
    lines = []
    for complaint in complaints:
        lines.append((yield from _triage(complaint, allowed)))
    return lines


def _summary(complaints: list[Complaint], lines: list[str]) -> str:
    if not complaints:
        return f"{OFFLINE_SUMMARY_PREFIX}\nNo customer complaints were found in the task input."
    urgent = sum(c.urgency in _FOLLOW_UP_DUE_IN_DAYS for c in complaints)
    header = f"Triaged {len(complaints)} complaint(s); {urgent} need a fast response."
    return "\n".join([OFFLINE_SUMMARY_PREFIX, header, *lines])


class OfflineTriagePlanner(AgentProvider):
    name = "offline"
    model = "rule-based-triage-v1"
    uses_language_model = False

    def next_turn(self, messages: Sequence[TranscriptMessage], tools: Sequence[ToolSpec]) -> AgentTurn:
        task_message = next((m.content for m in messages if m.role == "user"), None) or ""
        complaints = [read_complaint(text) for text in split_complaints(extract_task_input(task_message))]
        results = [json.loads(m.content or "{}") for m in messages if m.role == "tool"]
        plan = _plan(complaints, frozenset(t.name for t in tools))
        try:
            name, arguments = next(plan)
            for result in results:
                name, arguments = plan.send(result)
        except StopIteration as finished:
            return AgentTurn(content=_summary(complaints, finished.value))
        arguments = json.loads(json.dumps(arguments))  # enums -> plain JSON values
        call_number = len(results) + 1
        call = ToolCallRequest(
            id=f"offline_call_{call_number}",
            name=name,
            arguments=arguments,
            raw_arguments=json.dumps(arguments),
        )
        return AgentTurn(content=f"{_STEP_NOTES[name]}.", tool_calls=(call,))
