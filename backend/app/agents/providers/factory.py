from app.agents.providers.base import AgentProvider
from app.agents.providers.offline_planner import OfflineTriagePlanner
from app.agents.providers.openai_provider import OpenAIAgentProvider
from app.core.config import Settings


def build_provider(settings: Settings) -> AgentProvider:
    if settings.ai_provider == "openai":
        return OpenAIAgentProvider(settings)
    return OfflineTriagePlanner()
