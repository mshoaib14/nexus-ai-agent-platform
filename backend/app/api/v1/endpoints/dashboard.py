from fastapi import APIRouter

from app.api.deps import DbSession, Membership
from app.schemas.dashboard import DashboardOut
from app.services.dashboard import DashboardService

router = APIRouter(prefix="/workspaces/{workspace_id}", tags=["dashboard"])


@router.get("/dashboard", response_model=DashboardOut)
def get_dashboard(membership: Membership, db: DbSession) -> DashboardOut:
    """Counts across the workspace: task outcomes over the last 30 days and the work still open."""
    return DashboardService(db).overview(membership.workspace_id)
