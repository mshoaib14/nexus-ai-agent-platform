from fastapi import APIRouter

from app.api.v1.endpoints import agents, approvals, auth, dashboard, support, system, tasks, workspaces

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(workspaces.router)
api_router.include_router(agents.router)
api_router.include_router(tasks.router)
api_router.include_router(approvals.router)
api_router.include_router(support.router)
api_router.include_router(dashboard.router)
api_router.include_router(system.router)
