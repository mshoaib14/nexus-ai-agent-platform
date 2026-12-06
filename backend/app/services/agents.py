import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models.agent import Agent
from app.repositories.agents import AgentRepository
from app.schemas.agents import AgentCreate, AgentUpdate

NAME_TAKEN_MESSAGE = "An agent with this name already exists in the workspace"


class AgentService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.agents = AgentRepository(db)

    def get(self, workspace_id: uuid.UUID, agent_id: uuid.UUID) -> Agent:
        agent = self.agents.get(workspace_id, agent_id)
        if agent is None:
            raise NotFoundError("Agent not found")
        return agent

    def create(self, workspace_id: uuid.UUID, created_by_id: uuid.UUID, request: AgentCreate) -> Agent:
        if self.agents.name_taken(workspace_id, request.name):
            raise ConflictError(NAME_TAKEN_MESSAGE, code="agent_name_taken")
        agent = self.agents.add(
            Agent(workspace_id=workspace_id, created_by_id=created_by_id, **request.model_dump())
        )
        self.db.commit()
        return agent

    def update(self, workspace_id: uuid.UUID, agent_id: uuid.UUID, changes: AgentUpdate) -> Agent:
        agent = self.get(workspace_id, agent_id)
        values = changes.model_dump(exclude_unset=True)
        if "name" in values and self.agents.name_taken(workspace_id, values["name"], exclude_id=agent.id):
            raise ConflictError(NAME_TAKEN_MESSAGE, code="agent_name_taken")
        for field, value in values.items():
            setattr(agent, field, value)
        self.db.commit()
        return agent
