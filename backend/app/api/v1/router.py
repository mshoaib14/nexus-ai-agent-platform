from fastapi import APIRouter

from app.api.v1.endpoints import agents, auth, workspaces

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(workspaces.router)
api_router.include_router(agents.router)
