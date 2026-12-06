import uuid
from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, get_settings
from app.core.exceptions import AuthenticationError, NotFoundError, PermissionDeniedError
from app.core.rate_limit import rate_limiter
from app.core.security import decode_access_token
from app.db.session import get_db, get_session_factory
from app.models.enums import MANAGER_ROLES, MemberRole
from app.models.user import User
from app.models.workspace import WorkspaceMember
from app.repositories.users import UserRepository
from app.repositories.workspaces import WorkspaceRepository
from app.workers.task_worker import process_task

DbSession = Annotated[Session, Depends(get_db)]
SettingsDep = Annotated[Settings, Depends(get_settings)]
SessionFactoryDep = Annotated[sessionmaker[Session], Depends(get_session_factory)]

_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    db: DbSession,
    settings: SettingsDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> User:
    if credentials is None:
        raise AuthenticationError("Authentication required", headers={"WWW-Authenticate": "Bearer"})
    user_id = decode_access_token(credentials.credentials, settings)
    user = UserRepository(db).get(user_id) if user_id else None
    if user is None:
        raise AuthenticationError("Invalid or expired token", headers={"WWW-Authenticate": "Bearer"})
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_membership(workspace_id: uuid.UUID, user: CurrentUser, db: DbSession) -> WorkspaceMember:
    membership = WorkspaceRepository(db).get_membership(workspace_id, user.id)
    if membership is None:
        # 404 rather than 403, so workspace ids of other tenants cannot be probed.
        raise NotFoundError("Workspace not found")
    return membership


Membership = Annotated[WorkspaceMember, Depends(get_membership)]


def require_manager(membership: Membership) -> WorkspaceMember:
    if MemberRole(membership.role) not in MANAGER_ROLES:
        raise PermissionDeniedError("Only workspace owners and admins can do this")
    return membership


ManagerMembership = Annotated[WorkspaceMember, Depends(require_manager)]


def client_ip(request: Request, settings: SettingsDep) -> str:
    if settings.trust_proxy_headers:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            # The last hop was added by our own proxy, so it is the one we can trust.
            return forwarded.split(",")[-1].strip()
    return request.client.host if request.client else "unknown"


def limit_by_ip(scope: str, limit_setting: str) -> Callable[..., None]:
    def dependency(request: Request, settings: SettingsDep) -> None:
        rate_limiter.check(f"{scope}:ip:{client_ip(request, settings)}", getattr(settings, limit_setting))

    return dependency


def limit_by_user(scope: str, limit_setting: str) -> Callable[..., None]:
    def dependency(user: CurrentUser, settings: SettingsDep) -> None:
        rate_limiter.check(f"{scope}:user:{user.id}", getattr(settings, limit_setting))

    return dependency


TaskDispatcher = Callable[[uuid.UUID], None]


def get_task_dispatcher() -> TaskDispatcher:
    """The function that runs a queued task after the response is sent; tests swap it out."""
    return process_task


Dispatcher = Annotated[TaskDispatcher, Depends(get_task_dispatcher)]
