"""Rebuilds the conversation sent to the provider from the stored execution steps."""

import json
from collections.abc import Sequence
from typing import Any

from app.agents.prompts import build_system_prompt, build_task_message
from app.agents.providers.base import ToolCallRequest, TranscriptMessage
from app.models.enums import StepKind, StepStatus
from app.models.task import ExecutionStep, Task


def tool_result_payload(step: ExecutionStep) -> dict[str, Any]:
    """What the agent sees as the result of a tool call."""
    if step.status == StepStatus.SUCCEEDED:
        return step.output or {}
    if step.status == StepStatus.REJECTED:
        return step.output or {"rejected": True}
    return {"error": step.error or f"The call ended with status '{step.status}'"}


def _call_request(step: ExecutionStep) -> ToolCallRequest:
    return ToolCallRequest(
        id=step.tool_call_id or "",
        name=step.tool_name or "",
        arguments=step.arguments,
        raw_arguments=json.dumps(step.arguments or {}),
    )


def build_transcript(
    task: Task, workspace_name: str, steps: Sequence[ExecutionStep]
) -> list[TranscriptMessage]:
    messages = [
        TranscriptMessage("system", build_system_prompt(workspace_name, task.agent.instructions)),
        TranscriptMessage("user", build_task_message(task.title, task.input)),
    ]
    turns: list[tuple[ExecutionStep, list[ExecutionStep]]] = []
    for step in steps:
        if step.kind == StepKind.ASSISTANT_MESSAGE:
            turns.append((step, []))
        elif turns:
            turns[-1][1].append(step)
    for message_step, call_steps in turns:
        messages.append(
            TranscriptMessage(
                "assistant", message_step.content, tool_calls=tuple(_call_request(s) for s in call_steps)
            )
        )
        messages.extend(
            TranscriptMessage("tool", json.dumps(tool_result_payload(s)), tool_call_id=s.tool_call_id)
            for s in call_steps
        )
    return messages
