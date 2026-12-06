import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.agents.tools.registry import all_tools
from app.api.deps import DbSession, ManagerMembership, Membership
from app.repositories.agents import AgentRepository
from app.schemas.agents import AgentCreate, AgentOut, AgentUpdate, ToolOut
from app.schemas.common import Page, PageParams, page_params
from app.services.agents import AgentService

router = APIRouter(prefix="/workspaces/{workspace_id}", tags=["agents"])


@router.get("/tools", response_model=list[ToolOut])
def list_tools(_: Membership) -> list[ToolOut]:
    """Tools an agent can be allowed to use."""
    return [
        ToolOut(
            name=tool.name,
            title=tool.title,
            description=tool.description,
            requires_approval=tool.requires_approval,
            parameters=tool.parameters_schema(),
        )
        for tool in all_tools()
    ]


@router.get("/agents", response_model=Page[AgentOut])
def list_agents(
    membership: Membership,
    db: DbSession,
    page: Annotated[PageParams, Depends(page_params)],
    include_archived: Annotated[bool, Query()] = False,
) -> Page[AgentOut]:
    agents, total = AgentRepository(db).list(membership.workspace_id, page, include_archived=include_archived)
    return Page(
        items=[AgentOut.model_validate(a) for a in agents], total=total, limit=page.limit, offset=page.offset
    )


@router.post("/agents", response_model=AgentOut, status_code=status.HTTP_201_CREATED)
def create_agent(request: AgentCreate, membership: ManagerMembership, db: DbSession) -> AgentOut:
    agent = AgentService(db).create(membership.workspace_id, membership.user_id, request)
    return AgentOut.model_validate(agent)


@router.get("/agents/{agent_id}", response_model=AgentOut)
def get_agent(agent_id: uuid.UUID, membership: Membership, db: DbSession) -> AgentOut:
    return AgentOut.model_validate(AgentService(db).get(membership.workspace_id, agent_id))


@router.patch("/agents/{agent_id}", response_model=AgentOut)
def update_agent(
    agent_id: uuid.UUID, changes: AgentUpdate, membership: ManagerMembership, db: DbSession
) -> AgentOut:
    """Edit an agent. Set `is_active` to false to archive it; its task history is kept."""
    return AgentOut.model_validate(AgentService(db).update(membership.workspace_id, agent_id, changes))
