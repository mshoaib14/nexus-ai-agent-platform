import json
from collections.abc import Sequence
from typing import Any

import openai

from app.agents.providers.base import (
    AgentProvider,
    AgentProviderError,
    AgentTurn,
    ToolCallRequest,
    ToolSpec,
    TranscriptMessage,
)
from app.core.config import Settings


def _to_openai_message(message: TranscriptMessage) -> dict[str, Any]:
    if message.role == "tool":
        return {"role": "tool", "tool_call_id": message.tool_call_id, "content": message.content or ""}
    payload: dict[str, Any] = {"role": message.role, "content": message.content}
    if message.tool_calls:
        payload["tool_calls"] = [
            {
                "id": call.id,
                "type": "function",
                "function": {
                    "name": call.name,
                    "arguments": call.raw_arguments or json.dumps(call.arguments),
                },
            }
            for call in message.tool_calls
        ]
    return payload


def _parse_arguments(raw: str) -> dict[str, Any] | None:
    try:
        parsed = json.loads(raw or "{}")
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, dict) else None


class OpenAIAgentProvider(AgentProvider):
    name = "openai"
    uses_language_model = True

    def __init__(self, settings: Settings) -> None:
        if settings.openai_api_key is None:
            raise AgentProviderError("OPENAI_API_KEY is not configured")
        self.model = settings.openai_model
        self.temperature = settings.ai_temperature
        self.client = openai.OpenAI(
            api_key=settings.openai_api_key.get_secret_value(),
            base_url=settings.openai_base_url,
            timeout=settings.ai_request_timeout_seconds,
            max_retries=2,
        )

    def next_turn(self, messages: Sequence[TranscriptMessage], tools: Sequence[ToolSpec]) -> AgentTurn:
        request: dict[str, Any] = {
            "model": self.model,
            "temperature": self.temperature,
            "messages": [_to_openai_message(m) for m in messages],
        }
        if tools:
            request["tools"] = [
                {
                    "type": "function",
                    "function": {"name": t.name, "description": t.description, "parameters": t.parameters},
                }
                for t in tools
            ]
        try:
            response = self.client.chat.completions.create(**request)
        except openai.OpenAIError as exc:
            # Provider messages can include request details; keep only the error type.
            raise AgentProviderError(f"The AI provider request failed ({type(exc).__name__})") from exc
        message = response.choices[0].message
        calls = tuple(
            ToolCallRequest(
                id=call.id,
                name=call.function.name,
                arguments=_parse_arguments(call.function.arguments),
                raw_arguments=call.function.arguments,
            )
            for call in message.tool_calls or []
            if call.type == "function"
        )
        return AgentTurn(content=message.content, tool_calls=calls)
