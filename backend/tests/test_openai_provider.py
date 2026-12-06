"""The OpenAI provider against a local server that returns fixed chat-completion responses."""

import json
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any

import pytest
from pydantic import SecretStr

from app.agents.providers.base import AgentProviderError, ToolCallRequest, ToolSpec, TranscriptMessage
from app.agents.providers.openai_provider import OpenAIAgentProvider
from app.core.config import get_settings


class FakeCompletions:
    """Serves /chat/completions with a queued reply and keeps the request bodies."""

    def __init__(self) -> None:
        self.requests: list[dict[str, Any]] = []
        self.reply: tuple[int, dict[str, Any]] = (200, {})
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                length = int(self.headers.get("Content-Length", 0))
                fake.requests.append(json.loads(self.rfile.read(length)))
                status, body = fake.reply
                payload = json.dumps(body).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, *_: Any) -> None:
                return

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.base_url = f"http://127.0.0.1:{self.server.server_port}/v1"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def answer(self, message: dict[str, Any]) -> None:
        self.reply = (
            200,
            {
                "id": "chatcmpl-test",
                "object": "chat.completion",
                "created": 0,
                "model": "gpt-4o-mini",
                "choices": [{"index": 0, "message": message, "finish_reason": "stop"}],
            },
        )


@pytest.fixture
def fake() -> Iterator[FakeCompletions]:
    server = FakeCompletions()
    yield server
    server.server.shutdown()
    server.server.server_close()


@pytest.fixture
def provider(fake: FakeCompletions) -> OpenAIAgentProvider:
    settings = get_settings().model_copy(
        update={"openai_api_key": SecretStr("test-key"), "openai_base_url": fake.base_url}
    )
    return OpenAIAgentProvider(settings)


TOOLS = [ToolSpec("log_issue", "Log an issue", {"type": "object", "properties": {}})]
HISTORY = [
    TranscriptMessage("system", "You triage support mail."),
    TranscriptMessage("user", "Task: Inbox"),
    TranscriptMessage(
        "assistant",
        None,
        tool_calls=(ToolCallRequest("c1", "log_issue", {"title": "x"}, '{"title": "x"}'),),
    ),
    TranscriptMessage("tool", '{"issue_id": "i1"}', tool_call_id="c1"),
]


def tool_call(call_id: str, arguments: str) -> dict[str, Any]:
    return {"id": call_id, "type": "function", "function": {"name": "log_issue", "arguments": arguments}}


def test_transcript_and_tools_are_sent_in_openai_format(
    fake: FakeCompletions, provider: OpenAIAgentProvider
) -> None:
    fake.answer({"role": "assistant", "content": "Done."})

    turn = provider.next_turn(HISTORY, TOOLS)

    assert (turn.content, turn.tool_calls) == ("Done.", ())
    sent = fake.requests[0]
    assert sent["model"] == "gpt-4o-mini"
    assert [m["role"] for m in sent["messages"]] == ["system", "user", "assistant", "tool"]
    assert sent["messages"][2]["tool_calls"][0]["function"] == {
        "name": "log_issue",
        "arguments": '{"title": "x"}',
    }
    assert sent["messages"][3] == {"role": "tool", "tool_call_id": "c1", "content": '{"issue_id": "i1"}'}
    assert sent["tools"][0]["function"]["name"] == "log_issue"


def test_tool_calls_are_parsed_and_bad_json_is_kept_as_none(
    fake: FakeCompletions, provider: OpenAIAgentProvider
) -> None:
    fake.answer(
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [tool_call("c1", '{"title": "Late parcel"}'), tool_call("c2", "{not json")],
        }
    )

    turn = provider.next_turn(HISTORY[:2], TOOLS)

    good, bad = turn.tool_calls
    assert (good.id, good.name, good.arguments) == ("c1", "log_issue", {"title": "Late parcel"})
    assert (bad.id, bad.arguments, bad.raw_arguments) == ("c2", None, "{not json")


def test_provider_errors_hide_the_response_body(fake: FakeCompletions, provider: OpenAIAgentProvider) -> None:
    fake.reply = (400, {"error": {"message": "secret request details", "type": "invalid_request_error"}})

    with pytest.raises(AgentProviderError) as raised:
        provider.next_turn(HISTORY[:2], TOOLS)

    assert "secret" not in str(raised.value)
    assert "BadRequestError" in str(raised.value)


def test_missing_api_key_is_reported() -> None:
    with pytest.raises(AgentProviderError):
        OpenAIAgentProvider(get_settings().model_copy(update={"openai_api_key": None}))
