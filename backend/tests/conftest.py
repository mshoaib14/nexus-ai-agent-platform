import json
import os
import threading
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

import pytest

# Configure the app before anything imports it.
TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://nexus:nexus@localhost:5434/nexus_test"
)
os.environ.update(
    {
        "ENVIRONMENT": "test",
        "DATABASE_URL": TEST_DATABASE_URL,
        "AI_PROVIDER": "offline",
        "JWT_SECRET": "test-secret-that-is-long-enough-for-hs256-signing",
        "RATE_LIMIT_AUTH_PER_MINUTE": "1000",
        "RATE_LIMIT_TASKS_PER_MINUTE": "1000",
        "ALLOW_PRIVATE_WEBHOOK_HOSTS": "true",
        "LOG_LEVEL": "WARNING",
    }
)

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.rate_limit import rate_limiter  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import get_engine, get_session_factory  # noqa: E402
from app.main import app  # noqa: E402

BACKEND_DIR = Path(__file__).resolve().parent.parent
PASSWORD = "correct-horse-42"


def ensure_database(url: str) -> None:
    target = make_url(url)
    admin = create_engine(target.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        exists = connection.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": target.database}
        )
        if not exists:
            connection.execute(text(f'CREATE DATABASE "{target.database}"'))
    admin.dispose()


@pytest.fixture(scope="session", autouse=True)
def migrated_database() -> Iterator[None]:
    ensure_database(TEST_DATABASE_URL)
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    config.attributes["database_url"] = TEST_DATABASE_URL
    config.attributes["configure_logger"] = False
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    yield
    get_engine().dispose()


@pytest.fixture(autouse=True)
def clean_state() -> Iterator[None]:
    yield
    tables = ", ".join(table.name for table in Base.metadata.sorted_tables)
    with get_engine().begin() as connection:
        connection.execute(text(f"TRUNCATE {tables} CASCADE"))
    rate_limiter.reset()
    app.dependency_overrides.clear()


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def db() -> Iterator[Session]:
    with get_session_factory()() as session:
        yield session


@dataclass
class Account:
    email: str
    token: str
    workspace_id: str
    headers: dict[str, str] = field(init=False)

    def __post_init__(self) -> None:
        self.headers = {"Authorization": f"Bearer {self.token}"}

    def url(self, path: str = "") -> str:
        """URL of a resource inside this account's first workspace."""
        return f"/api/v1/workspaces/{self.workspace_id}{path}"


RegisterAccount = Callable[..., Account]


@pytest.fixture
def register(client: TestClient) -> RegisterAccount:
    counter = iter(range(1, 10_000))

    def register_account(email: str | None = None, workspace_name: str = "Support Team") -> Account:
        number = next(counter)
        email = email or f"user{number}@example.com"
        payload = {
            "email": email,
            "password": PASSWORD,
            "full_name": f"Test User {number}",
            "workspace_name": workspace_name,
        }
        response = client.post("/api/v1/auth/register", json=payload)
        assert response.status_code == 201, response.text
        token = response.json()["access_token"]
        me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).json()
        return Account(email=email, token=token, workspace_id=me["memberships"][0]["workspace_id"])

    return register_account


def error_code(response: Any) -> str:
    return str(response.json()["error"]["code"])


SUPPORT_INSTRUCTIONS = (
    "You triage customer complaints. Log each distinct problem, create follow-ups for urgent ones "
    "and alert the team about critical issues."
)
ALL_TOOLS = ["create_follow_up", "log_issue", "notify_team", "search_issues"]


CreateAgent = Callable[..., dict[str, Any]]


@pytest.fixture
def create_agent(client: TestClient) -> CreateAgent:
    def create(
        account: Account, name: str = "Support triage", tools: list[str] | None = None
    ) -> dict[str, Any]:
        response = client.post(
            account.url("/agents"),
            headers=account.headers,
            json={
                "name": name,
                "instructions": SUPPORT_INSTRUCTIONS,
                "allowed_tools": ALL_TOOLS if tools is None else tools,
            },
        )
        assert response.status_code == 201, response.text
        result: dict[str, Any] = response.json()
        return result

    return create


class WebhookReceiver:
    """A real HTTP server on localhost that records the notifications it receives."""

    def __init__(self) -> None:
        self.requests: list[dict[str, Any]] = []
        self.status_code = 200
        receiver = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                length = int(self.headers.get("Content-Length", 0))
                receiver.requests.append(json.loads(self.rfile.read(length)))
                self.send_response(receiver.status_code)
                self.end_headers()

            def log_message(self, *_: Any) -> None:
                return

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}/hooks/team"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def __enter__(self) -> "WebhookReceiver":
        self.thread.start()
        return self

    def __exit__(self, *_: object) -> None:
        self.server.shutdown()
        self.server.server_close()


@pytest.fixture
def webhook_receiver() -> Iterator[WebhookReceiver]:
    with WebhookReceiver() as receiver:
        yield receiver
