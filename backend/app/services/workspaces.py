import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError, PermissionDeniedError
from app.models.enums import MemberRole
from app.models.user import User
from app.models.workspace import Workspace, WorkspaceMember
from app.repositories.users import UserRepository
from app.repositories.workspaces import WorkspaceRepository
from app.schemas.workspaces import MemberAdd, WorkspaceUpdate


class WorkspaceService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.workspaces = WorkspaceRepository(db)

    def add_workspace(self, *, owner: User, name: str) -> WorkspaceMember:
        """Stage a workspace owned by `owner`; the caller commits (used by registration)."""
        workspace = self.workspaces.add(Workspace(name=name))
        return self.workspaces.add_member(
            WorkspaceMember(workspace_id=workspace.id, user_id=owner.id, role=MemberRole.OWNER.value)
        )

    def create_workspace(self, *, owner: User, name: str) -> WorkspaceMember:
        membership = self.add_workspace(owner=owner, name=name)
        self.db.commit()
        return membership

    def update(self, workspace: Workspace, changes: WorkspaceUpdate) -> Workspace:
        if changes.name is not None:
            workspace.name = changes.name
        if changes.team_webhook_url is not None:
            workspace.team_webhook_url = str(changes.team_webhook_url) or None
        self.db.commit()
        return workspace

    def add_member(self, workspace_id: uuid.UUID, request: MemberAdd) -> WorkspaceMember:
        user = UserRepository(self.db).get_by_email(request.email)
        if user is None:
            raise NotFoundError(
                "No account uses this e-mail. Ask the person to sign up first.", code="user_not_found"
            )
        if self.workspaces.get_membership(workspace_id, user.id) is not None:
            raise ConflictError("This person is already a member", code="already_member")
        member = self.workspaces.add_member(
            WorkspaceMember(workspace_id=workspace_id, user_id=user.id, role=request.role.value)
        )
        self.db.commit()
        return member

    def remove_member(self, workspace_id: uuid.UUID, member_id: uuid.UUID) -> None:
        member = self.workspaces.get_member(workspace_id, member_id)
        if member is None:
            raise NotFoundError("Member not found")
        if member.role == MemberRole.OWNER:
            raise PermissionDeniedError("The workspace owner cannot be removed")
        self.workspaces.remove_member(member)
        self.db.commit()
