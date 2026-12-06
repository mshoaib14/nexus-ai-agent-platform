from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, ClassVar

from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.task import Task
from app.models.workspace import Workspace


class ToolExecutionError(Exception):
    """The tool ran but could not complete; the message is returned to the agent and shown to users."""


@dataclass(frozen=True)
class ToolContext:
    db: Session
    settings: Settings
    workspace: Workspace
    task: Task


class Tool[ArgsT: BaseModel](ABC):
    name: ClassVar[str]
    title: ClassVar[str]
    description: ClassVar[str]
    arguments_model: ClassVar[type[BaseModel]]
    # Protected tools pause the task until a workspace manager approves the call.
    requires_approval: ClassVar[bool] = False

    def parameters_schema(self) -> dict[str, Any]:
        return self.arguments_model.model_json_schema()

    def parse_arguments(self, raw: dict[str, Any]) -> ArgsT:
        return self.arguments_model.model_validate(raw)  # type: ignore[return-value]

    @abstractmethod
    def execute(self, arguments: ArgsT, context: ToolContext) -> dict[str, Any]:
        """Perform the operation and return a JSON-serialisable result."""
