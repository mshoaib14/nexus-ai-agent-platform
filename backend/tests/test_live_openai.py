"""A real run against the OpenAI API. Skipped unless OPENAI_API_KEY is set."""

import os

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.agents.providers.openai_provider import OpenAIAgentProvider
from app.api.deps import get_task_dispatcher
from app.core.config import get_settings
from app.main import app
from app.workers.task_worker import process_task
from tests.conftest import CreateAgent, RegisterAccount

API_KEY = os.environ.get("OPENAI_API_KEY", "")

pytestmark = [
    pytest.mark.live_ai,
    pytest.mark.skipif(not API_KEY, reason="OPENAI_API_KEY is not set"),
]


def test_language_model_triages_a_complaint_with_real_tools(
    client: TestClient, register: RegisterAccount, create_agent: CreateAgent
) -> None:
    settings = get_settings().model_copy(
        update={"ai_provider": "openai", "openai_api_key": SecretStr(API_KEY)}
    )
    provider = OpenAIAgentProvider(settings)
    app.dependency_overrides[get_task_dispatcher] = lambda: lambda task_id: process_task(task_id, provider)
    owner = register()
    agent = create_agent(owner, tools=["search_issues", "log_issue"])

    response = client.post(
        owner.url("/tasks"),
        headers=owner.headers,
        json={
            "agent_id": agent["id"],
            "title": "One complaint",
            "input": "From: Ana Diaz\nMy invoice for March shows a charge I never agreed to. Please fix it.",
        },
    )
    task = client.get(owner.url(f"/tasks/{response.json()['id']}"), headers=owner.headers).json()

    assert task["status"] == "completed", task["error"]
    assert task["provider"] == "openai"
    logged = [s for s in task["steps"] if s["tool_name"] == "log_issue" and s["status"] == "succeeded"]
    assert logged, "the model should log the complaint with the log_issue tool"
    assert task["result"]
