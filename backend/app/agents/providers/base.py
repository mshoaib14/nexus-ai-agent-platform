from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any, Literal


class AgentProviderError(Exception):
    """The provider could not produce a turn; the message is safe to show to users."""


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    parameters: dict[str, Any]


@dataclass(frozen=True)
class ToolCallRequest:
    id: str
    name: str
    # None when the provider sent arguments that are not valid JSON.
    arguments: dict[str, Any] | None
    raw_arguments: str = ""


@dataclass(frozen=True)
class TranscriptMessage:
    role: Literal["system", "user", "assistant", "tool"]
    content: str | None
    tool_calls: tuple[ToolCallRequest, ...] = field(default_factory=tuple)
    tool_call_id: str | None = None


@dataclass(frozen=True)
class AgentTurn:
    content: str | None
    tool_calls: tuple[ToolCallRequest, ...] = field(default_factory=tuple)


class AgentProvider(ABC):
    name: str
    model: str
    uses_language_model: bool

    @abstractmethod
    def next_turn(self, messages: Sequence[TranscriptMessage], tools: Sequence[ToolSpec]) -> AgentTurn:
        """Decide the agent's next action from the conversation so far."""
