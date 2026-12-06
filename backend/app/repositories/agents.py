import uuid
from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.agent import Agent
from app.repositories.pagination import paginate
from app.schemas.common import PageParams


class AgentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, agent: Agent) -> Agent:
        self.db.add(agent)
        self.db.flush()
        return agent

    def get(self, workspace_id: uuid.UUID, agent_id: uuid.UUID) -> Agent | None:
        return self.db.scalar(select(Agent).where(Agent.workspace_id == workspace_id, Agent.id == agent_id))

    def name_taken(self, workspace_id: uuid.UUID, name: str, *, exclude_id: uuid.UUID | None = None) -> bool:
        statement = select(Agent.id).where(Agent.workspace_id == workspace_id, Agent.name == name)
        if exclude_id:
            statement = statement.where(Agent.id != exclude_id)
        return self.db.scalar(statement) is not None

    def list(
        self, workspace_id: uuid.UUID, page: PageParams, *, include_archived: bool
    ) -> tuple[Sequence[Agent], int]:
        statement = select(Agent).where(Agent.workspace_id == workspace_id)
        if not include_archived:
            statement = statement.where(Agent.is_active.is_(True))
        return paginate(self.db, statement.order_by(Agent.is_active.desc(), Agent.name), page)

    def count_active(self, workspace_id: uuid.UUID) -> int:
        statement = select(func.count()).where(Agent.workspace_id == workspace_id, Agent.is_active.is_(True))
        return self.db.scalar(statement) or 0
