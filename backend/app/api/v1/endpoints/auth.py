from fastapi import APIRouter, Depends, status

from app.api.deps import CurrentUser, DbSession, SettingsDep, limit_by_ip
from app.models.enums import MemberRole
from app.repositories.workspaces import WorkspaceRepository
from app.schemas.auth import LoginRequest, MembershipOut, ProfileOut, RegisterRequest, TokenResponse, UserOut
from app.services.auth import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])
auth_rate_limit = Depends(limit_by_ip("auth", "rate_limit_auth_per_minute"))


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[auth_rate_limit],
)
def register(request: RegisterRequest, db: DbSession, settings: SettingsDep) -> TokenResponse:
    """Create an account and its first workspace, and sign in."""
    return AuthService(db, settings).register(request)


@router.post("/login", response_model=TokenResponse, dependencies=[auth_rate_limit])
def login(request: LoginRequest, db: DbSession, settings: SettingsDep) -> TokenResponse:
    return AuthService(db, settings).login(request)


@router.get("/me", response_model=ProfileOut)
def me(user: CurrentUser, db: DbSession) -> ProfileOut:
    memberships = [
        MembershipOut(workspace_id=m.workspace_id, workspace_name=m.workspace.name, role=MemberRole(m.role))
        for m in WorkspaceRepository(db).list_memberships(user.id)
    ]
    return ProfileOut(**UserOut.model_validate(user).model_dump(), memberships=memberships)
