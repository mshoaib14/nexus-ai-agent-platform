from fastapi.testclient import TestClient

from tests.conftest import SUPPORT_INSTRUCTIONS, CreateAgent, RegisterAccount, error_code


def test_tool_catalog_lists_registered_tools_with_approval_flags(
    client: TestClient, register: RegisterAccount
) -> None:
    owner = register()
    tools = {t["name"]: t for t in client.get(owner.url("/tools"), headers=owner.headers).json()}
    assert set(tools) == {"search_issues", "log_issue", "create_follow_up", "notify_team"}
    assert tools["notify_team"]["requires_approval"] is True
    assert tools["log_issue"]["requires_approval"] is False
    assert "urgency" in tools["log_issue"]["parameters"]["properties"]


def test_manager_creates_agent_with_allowed_tools(client: TestClient, register: RegisterAccount) -> None:
    owner = register()
    response = client.post(
        owner.url("/agents"),
        headers=owner.headers,
        json={
            "name": "  Support triage ",
            "instructions": SUPPORT_INSTRUCTIONS,
            "allowed_tools": ["log_issue", "search_issues", "log_issue"],
        },
    )
    assert response.status_code == 201
    agent = response.json()
    assert agent["name"] == "Support triage"
    assert agent["allowed_tools"] == ["log_issue", "search_issues"]
    assert agent["is_active"] is True

    fetched = client.get(owner.url(f"/agents/{agent['id']}"), headers=owner.headers).json()
    assert fetched == agent


def test_unknown_tools_and_short_instructions_are_rejected(
    client: TestClient, register: RegisterAccount
) -> None:
    owner = register()
    response = client.post(
        owner.url("/agents"),
        headers=owner.headers,
        json={"name": "Bad", "instructions": "too short", "allowed_tools": ["delete_database"]},
    )
    assert response.status_code == 422
    messages = {d["field"]: d["message"] for d in response.json()["error"]["details"]}
    assert "delete_database" in messages["allowed_tools"]
    assert "instructions" in messages


def test_agent_names_are_unique_per_workspace(
    client: TestClient, register: RegisterAccount, create_agent: CreateAgent
) -> None:
    ana, ben = register(), register()
    create_agent(ana, name="Triage")
    create_agent(ben, name="Triage")
    duplicate = client.post(
        ana.url("/agents"), headers=ana.headers, json={"name": "Triage", "instructions": SUPPORT_INSTRUCTIONS}
    )
    assert duplicate.status_code == 409
    assert error_code(duplicate) == "agent_name_taken"


def test_configuring_tools_and_archiving_an_agent(
    client: TestClient, register: RegisterAccount, create_agent: CreateAgent
) -> None:
    owner = register()
    agent = create_agent(owner, tools=["log_issue"])
    updated = client.patch(
        owner.url(f"/agents/{agent['id']}"),
        headers=owner.headers,
        json={"allowed_tools": ["log_issue", "notify_team"]},
    ).json()
    assert updated["allowed_tools"] == ["log_issue", "notify_team"]

    client.patch(owner.url(f"/agents/{agent['id']}"), headers=owner.headers, json={"is_active": False})
    active = client.get(owner.url("/agents"), headers=owner.headers).json()
    everything = client.get(owner.url("/agents?include_archived=true"), headers=owner.headers).json()
    assert active["total"] == 0
    assert everything["items"][0]["is_active"] is False


def test_members_can_view_but_not_manage_agents(
    client: TestClient, register: RegisterAccount, create_agent: CreateAgent
) -> None:
    owner, member = register(), register(email="member@example.com")
    client.post(owner.url("/members"), headers=owner.headers, json={"email": "member@example.com"})
    agent = create_agent(owner)

    assert client.get(owner.url("/agents"), headers=member.headers).json()["total"] == 1
    create = client.post(
        owner.url("/agents"),
        headers=member.headers,
        json={"name": "Mine", "instructions": SUPPORT_INSTRUCTIONS},
    )
    edit = client.patch(owner.url(f"/agents/{agent['id']}"), headers=member.headers, json={"name": "Mine"})
    assert create.status_code == edit.status_code == 403


def test_agents_are_isolated_between_workspaces(
    client: TestClient, register: RegisterAccount, create_agent: CreateAgent
) -> None:
    ana, ben = register(), register()
    agent = create_agent(ana)
    assert client.get(ana.url(f"/agents/{agent['id']}"), headers=ben.headers).status_code == 404
    assert client.get(ben.url(f"/agents/{agent['id']}"), headers=ben.headers).status_code == 404
    assert client.get(ben.url("/agents"), headers=ben.headers).json()["total"] == 0
