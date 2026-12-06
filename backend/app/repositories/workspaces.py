import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.workspace import Workspace, WorkspaceMember


class WorkspaceRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, workspace: Workspace) -> Workspace:
        self.db.add(workspace)
        self.db.flush()
        return workspace

    def add_member(self, member: WorkspaceMember) -> WorkspaceMember:
        self.db.add(member)
        self.db.flush()
        return member

    def get_membership(self, workspace_id: uuid.UUID, user_id: uuid.UUID) -> WorkspaceMember | None:
        return self.db.scalar(
            select(WorkspaceMember).where(
                WorkspaceMember.workspace_id == workspace_id, WorkspaceMember.user_id == user_id
            )
        )

    def get_member(self, workspace_id: uuid.UUID, member_id: uuid.UUID) -> WorkspaceMember | None:
        return self.db.scalar(
            select(WorkspaceMember).where(
                WorkspaceMember.workspace_id == workspace_id, WorkspaceMember.id == member_id
            )
        )

    def list_memberships(self, user_id: uuid.UUID) -> list[WorkspaceMember]:
        rows = self.db.scalars(
            select(WorkspaceMember)
            .join(Workspace)
            .where(WorkspaceMember.user_id == user_id)
            .order_by(Workspace.created_at)
        )
        return list(rows)

    def list_members(self, workspace_id: uuid.UUID) -> list[WorkspaceMember]:
        rows = self.db.scalars(
            select(WorkspaceMember)
            .where(WorkspaceMember.workspace_id == workspace_id)
            .order_by(WorkspaceMember.created_at)
        )
        return list(rows)

    def remove_member(self, member: WorkspaceMember) -> None:
        self.db.delete(member)
        self.db.flush()
