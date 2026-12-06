import uuid

from fastapi import APIRouter, Response, status

from app.api.deps import CurrentUser, DbSession, ManagerMembership, Membership
from app.models.enums import MemberRole
from app.repositories.workspaces import WorkspaceRepository
from app.schemas.workspaces import (
    MemberAdd,
    MemberOut,
    WorkspaceCreate,
    WorkspaceOut,
    WorkspaceUpdate,
    WorkspaceWithRoleOut,
)
from app.services.workspaces import WorkspaceService

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


def _with_role(role: str, workspace: WorkspaceOut) -> WorkspaceWithRoleOut:
    return WorkspaceWithRoleOut(**workspace.model_dump(), role=MemberRole(role))


@router.get("", response_model=list[WorkspaceWithRoleOut])
def list_workspaces(user: CurrentUser, db: DbSession) -> list[WorkspaceWithRoleOut]:
    return [
        _with_role(m.role, WorkspaceOut.model_validate(m.workspace))
        for m in WorkspaceRepository(db).list_memberships(user.id)
    ]


@router.post("", response_model=WorkspaceWithRoleOut, status_code=status.HTTP_201_CREATED)
def create_workspace(request: WorkspaceCreate, user: CurrentUser, db: DbSession) -> WorkspaceWithRoleOut:
    membership = WorkspaceService(db).create_workspace(owner=user, name=request.name)
    return _with_role(membership.role, WorkspaceOut.model_validate(membership.workspace))


@router.get("/{workspace_id}", response_model=WorkspaceWithRoleOut)
def get_workspace(membership: Membership) -> WorkspaceWithRoleOut:
    return _with_role(membership.role, WorkspaceOut.model_validate(membership.workspace))


@router.patch("/{workspace_id}", response_model=WorkspaceWithRoleOut)
def update_workspace(
    changes: WorkspaceUpdate, membership: ManagerMembership, db: DbSession
) -> WorkspaceWithRoleOut:
    workspace = WorkspaceService(db).update(membership.workspace, changes)
    return _with_role(membership.role, WorkspaceOut.model_validate(workspace))


@router.get("/{workspace_id}/members", response_model=list[MemberOut])
def list_members(membership: Membership, db: DbSession) -> list[MemberOut]:
    members = WorkspaceRepository(db).list_members(membership.workspace_id)
    return [MemberOut.model_validate(member) for member in members]


@router.post("/{workspace_id}/members", response_model=MemberOut, status_code=status.HTTP_201_CREATED)
def add_member(request: MemberAdd, membership: ManagerMembership, db: DbSession) -> MemberOut:
    member = WorkspaceService(db).add_member(membership.workspace_id, request)
    return MemberOut.model_validate(member)


@router.delete("/{workspace_id}/members/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_member(member_id: uuid.UUID, membership: ManagerMembership, db: DbSession) -> Response:
    WorkspaceService(db).remove_member(membership.workspace_id, member_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
