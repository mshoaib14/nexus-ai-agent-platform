from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import User, WorkspaceMember
from tests.conftest import PASSWORD, RegisterAccount, error_code


def test_register_creates_user_and_owned_workspace(client: TestClient, db: Session) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "Ana@Example.com",
            "password": PASSWORD,
            "full_name": "Ana Silva",
            "workspace_name": "Acme Support",
        },
    )
    assert response.status_code == 201
    assert response.json()["token_type"] == "bearer"

    user = db.scalar(select(User).where(User.email == "ana@example.com"))
    assert user is not None
    assert user.password_hash != PASSWORD and user.password_hash.startswith("$argon2")
    membership = db.scalar(select(WorkspaceMember).where(WorkspaceMember.user_id == user.id))
    assert membership is not None
    assert membership.role == "owner"
    assert membership.workspace.name == "Acme Support"


def test_register_rejects_duplicate_email_case_insensitively(
    client: TestClient, register: RegisterAccount
) -> None:
    register(email="sam@example.com")
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "SAM@example.com", "password": PASSWORD, "full_name": "Sam", "workspace_name": "X"},
    )
    assert response.status_code == 409
    assert error_code(response) == "email_taken"


def test_register_validates_input(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "not-an-email", "password": "short", "full_name": "", "workspace_name": "X"},
    )
    assert response.status_code == 422
    fields = {detail["field"] for detail in response.json()["error"]["details"]}
    assert {"email", "password", "full_name"} <= fields


def test_login_returns_token_for_correct_password(client: TestClient, register: RegisterAccount) -> None:
    register(email="lee@example.com")
    response = client.post("/api/v1/auth/login", json={"email": "LEE@example.com", "password": PASSWORD})
    assert response.status_code == 200
    token = response.json()["access_token"]
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.json()["email"] == "lee@example.com"


def test_login_rejects_wrong_password_and_unknown_email_the_same_way(
    client: TestClient, register: RegisterAccount
) -> None:
    register(email="kim@example.com")
    wrong_password = client.post("/api/v1/auth/login", json={"email": "kim@example.com", "password": "nope"})
    unknown = client.post("/api/v1/auth/login", json={"email": "ghost@example.com", "password": "nope"})
    assert wrong_password.status_code == unknown.status_code == 401
    assert wrong_password.json() == unknown.json()


def test_protected_endpoints_require_a_valid_token(client: TestClient) -> None:
    assert client.get("/api/v1/auth/me").status_code == 401
    bad = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer not-a-jwt"})
    assert bad.status_code == 401
    assert error_code(bad) == "unauthenticated"


def test_login_is_rate_limited(client: TestClient) -> None:
    settings = get_settings()
    original = settings.rate_limit_auth_per_minute
    settings.rate_limit_auth_per_minute = 2
    try:
        codes = [
            client.post("/api/v1/auth/login", json={"email": "x@example.com", "password": "x"}).status_code
            for _ in range(3)
        ]
    finally:
        settings.rate_limit_auth_per_minute = original
    assert codes == [401, 401, 429]
