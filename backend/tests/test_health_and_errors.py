from fastapi.testclient import TestClient

from tests.conftest import RegisterAccount


def test_health_and_readiness(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/ready").json() == {"status": "ready", "database": "ok"}


def test_unknown_route_uses_error_envelope_and_request_id(client: TestClient) -> None:
    response = client.get("/api/v1/nope", headers={"X-Request-ID": "trace-123"})
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"
    assert response.headers["X-Request-ID"] == "trace-123"


def test_system_info_describes_the_offline_planner(client: TestClient, register: RegisterAccount) -> None:
    account = register()

    info = client.get("/api/v1/system/info", headers=account.headers)

    assert info.json() == {
        "ai_provider": "offline",
        "ai_model": "rule-based-triage-v1",
        "uses_language_model": False,
        "max_agent_steps": 25,
        "max_task_input_chars": 20000,
    }
    assert client.get("/api/v1/system/info").status_code == 401
