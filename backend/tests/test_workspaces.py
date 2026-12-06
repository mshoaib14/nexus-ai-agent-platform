from fastapi.testclient import TestClient

from tests.conftest import RegisterAccount, error_code


def test_member_sees_only_their_workspaces(client: TestClient, register: RegisterAccount) -> None:
    ana = register(workspace_name="Ana's team")
    register(workspace_name="Other team")
    workspaces = client.get("/api/v1/workspaces", headers=ana.headers).json()
    assert [w["name"] for w in workspaces] == ["Ana's team"]
    assert workspaces[0]["role"] == "owner"


def test_other_tenants_workspace_is_not_found(client: TestClient, register: RegisterAccount) -> None:
    ana, ben = register(), register()
    for method, path in [("GET", ""), ("PATCH", ""), ("GET", "/members")]:
        response = client.request(method, ben.url(path), headers=ana.headers, json={"name": "Taken"})
        assert response.status_code == 404, (method, path)


def test_owner_adds_member_who_then_gains_access(client: TestClient, register: RegisterAccount) -> None:
    owner, colleague = register(), register(email="colleague@example.com")
    added = client.post(
        owner.url("/members"),
        headers=owner.headers,
        json={"email": "colleague@example.com", "role": "member"},
    )
    assert added.status_code == 201
    assert added.json()["user"]["email"] == "colleague@example.com"

    assert client.get(owner.url(), headers=colleague.headers).json()["role"] == "member"
    duplicate = client.post(
        owner.url("/members"), headers=owner.headers, json={"email": "colleague@example.com"}
    )
    assert duplicate.status_code == 409


def test_adding_unknown_email_or_owner_role_is_rejected(
    client: TestClient, register: RegisterAccount
) -> None:
    owner = register()
    unknown = client.post(owner.url("/members"), headers=owner.headers, json={"email": "nobody@example.com"})
    assert unknown.status_code == 404
    assert error_code(unknown) == "user_not_found"
    second_owner = client.post(
        owner.url("/members"), headers=owner.headers, json={"email": owner.email, "role": "owner"}
    )
    assert second_owner.status_code == 422


def test_members_cannot_manage_the_workspace(client: TestClient, register: RegisterAccount) -> None:
    owner, member = register(), register(email="member@example.com")
    client.post(owner.url("/members"), headers=owner.headers, json={"email": "member@example.com"})

    rename = client.patch(owner.url(), headers=member.headers, json={"name": "Hijacked"})
    invite = client.post(owner.url("/members"), headers=member.headers, json={"email": owner.email})
    assert rename.status_code == invite.status_code == 403
    assert error_code(rename) == "forbidden"


def test_owner_cannot_be_removed_but_members_can(client: TestClient, register: RegisterAccount) -> None:
    owner, member = register(), register(email="member@example.com")
    client.post(owner.url("/members"), headers=owner.headers, json={"email": "member@example.com"})
    members = {
        m["user"]["email"]: m["id"] for m in client.get(owner.url("/members"), headers=owner.headers).json()
    }

    assert (
        client.delete(owner.url(f"/members/{members[owner.email]}"), headers=owner.headers).status_code == 403
    )
    assert (
        client.delete(owner.url(f"/members/{members[member.email]}"), headers=owner.headers).status_code
        == 204
    )
    assert client.get(owner.url(), headers=member.headers).status_code == 404


def test_webhook_url_is_validated_and_can_be_cleared(client: TestClient, register: RegisterAccount) -> None:
    owner = register()
    invalid = client.patch(owner.url(), headers=owner.headers, json={"team_webhook_url": "ftp://example.com"})
    assert invalid.status_code == 422

    saved = client.patch(
        owner.url(), headers=owner.headers, json={"team_webhook_url": "https://hooks.example.com/abc"}
    )
    assert saved.json()["team_webhook_url"] == "https://hooks.example.com/abc"
    cleared = client.patch(owner.url(), headers=owner.headers, json={"team_webhook_url": ""})
    assert cleared.json()["team_webhook_url"] is None


def test_user_can_create_additional_workspace(client: TestClient, register: RegisterAccount) -> None:
    ana = register()
    created = client.post("/api/v1/workspaces", headers=ana.headers, json={"name": "Second"})
    assert created.status_code == 201
    assert created.json()["role"] == "owner"
    assert len(client.get("/api/v1/workspaces", headers=ana.headers).json()) == 2
