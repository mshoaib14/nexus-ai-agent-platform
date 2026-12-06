from fastapi import APIRouter

from app.agents.providers.factory import describe_provider
from app.api.deps import CurrentUser, SettingsDep
from app.schemas.system import SystemInfo

router = APIRouter(prefix="/system", tags=["system"])


@router.get("/info", response_model=SystemInfo)
def system_info(_: CurrentUser, settings: SettingsDep) -> SystemInfo:
    """How agent runs are configured on this server, so the app can label them honestly."""
    provider, model = describe_provider(settings)
    return SystemInfo(
        ai_provider=provider,
        ai_model=model,
        uses_language_model=settings.uses_language_model,
        max_agent_steps=settings.max_agent_steps,
        max_task_input_chars=settings.max_task_input_chars,
    )
