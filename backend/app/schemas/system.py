from pydantic import BaseModel


class SystemInfo(BaseModel):
    ai_provider: str
    ai_model: str
    uses_language_model: bool
    max_agent_steps: int
    max_task_input_chars: int
