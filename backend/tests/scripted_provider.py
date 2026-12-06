from collections.abc import Sequence
from typing import Any

from app.agents.providers.base import (
    AgentProvider,
    AgentProviderError,
    AgentTurn,
    ToolCallRequest,
    ToolSpec,
    TranscriptMessage,
)


def call(name: str, arguments: dict[str, Any] | None, call_id: str = "") -> ToolCallRequest:
    return ToolCallRequest(id=call_id or f"call_{name}", name=name, arguments=arguments)


class ScriptedProvider(AgentProvider):
    """Plays back fixed turns, standing in for a language model in deterministic tests."""

    name = "scripted"
    model = "scripted-v1"
    uses_language_model = False

    def __init__(self, *turns: AgentTurn | Exception) -> None:
        self.turns = list(turns)
        self.received: list[list[TranscriptMessage]] = []
        self.offered_tools: list[list[str]] = []

    def next_turn(self, messages: Sequence[TranscriptMessage], tools: Sequence[ToolSpec]) -> AgentTurn:
        self.received.append(list(messages))
        self.offered_tools.append([t.name for t in tools])
        if not self.turns:
            raise AssertionError("The agent asked for more turns than the script has")
        turn = self.turns.pop(0)
        if isinstance(turn, Exception):
            raise turn
        return turn


__all__ = ["AgentProviderError", "AgentTurn", "ScriptedProvider", "call"]
