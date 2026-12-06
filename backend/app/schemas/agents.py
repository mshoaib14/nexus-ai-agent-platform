import uuid
from datetime import datetime
from typing import Annotated, Any

from pydantic import BaseModel, Field, StringConstraints, field_validator

from app.agents.tools.registry import tool_names
from app.schemas.common import ApiModel

AgentName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]
Instructions = Annotated[str, StringConstraints(strip_whitespace=True, min_length=20, max_length=8000)]


def _validate_tools(tools: list[str] | None) -> list[str] | None:
    if tools is None:
        return None
    unknown = sorted(set(tools) - tool_names())
    if unknown:
        raise ValueError(f"Unknown tools: {', '.join(unknown)}")
    return sorted(set(tools))


class AgentCreate(BaseModel):
    name: AgentName
    description: Description | None = None
    instructions: Instructions
    allowed_tools: list[str] = Field(default_factory=list)

    _check_tools = field_validator("allowed_tools")(_validate_tools)


class AgentUpdate(BaseModel):
    name: AgentName | None = None
    description: Description | None = None
    instructions: Instructions | None = None
    allowed_tools: list[str] | None = None
    is_active: bool | None = None

    _check_tools = field_validator("allowed_tools")(_validate_tools)


class AgentOut(ApiModel):
    id: uuid.UUID
    name: str
    description: str | None
    instructions: str
    allowed_tools: list[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ToolOut(BaseModel):
    name: str
    title: str
    description: str
    requires_approval: bool
    parameters: dict[str, Any]
