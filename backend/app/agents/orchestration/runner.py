import logging
import time
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, ValidationError
from sqlalchemy.orm import Session

from app.agents.orchestration.transcript import build_transcript
from app.agents.providers.base import AgentProvider, AgentProviderError, ToolCallRequest, ToolSpec
from app.agents.tools.base import Tool, ToolContext, ToolExecutionError
from app.agents.tools.registry import get_tool
from app.core.config import Settings
from app.models.enums import ApprovalStatus, StepKind, StepStatus, TaskStatus
from app.models.task import ApprovalRequest, ExecutionStep, Task
from app.models.workspace import Workspace
from app.repositories.tasks import ApprovalRepository, StepRepository

logger = logging.getLogger(__name__)

UNEXPECTED_ERROR_MESSAGE = "The run stopped because of an unexpected error."
_MAX_VALIDATION_MESSAGES = 5


def _validation_message(exc: ValidationError) -> str:
    problems = [
        f"{'.'.join(str(part) for part in error['loc']) or 'arguments'}: {error['msg']}"
        for error in exc.errors()[:_MAX_VALIDATION_MESSAGES]
    ]
    return "Invalid arguments. " + "; ".join(problems)


class AgentRunner:
    """Executes one claimed task until it completes, fails or waits for an approval."""

    def __init__(self, db: Session, settings: Settings, provider: AgentProvider) -> None:
        self.db = db
        self.settings = settings
        self.provider = provider
        self.steps = StepRepository(db)
        self.approvals = ApprovalRepository(db)

    def run(self, task: Task) -> None:
        task.provider, task.model = self.provider.name, self.provider.model
        try:
            if self._apply_decisions(task):
                self._loop(task)
        except AgentProviderError as exc:
            self._finish(task, TaskStatus.FAILED, error=str(exc))
        except Exception:
            logger.exception("Agent run failed", extra={"task_id": str(task.id)})
            self.db.rollback()
            self._finish(task, TaskStatus.FAILED, error=UNEXPECTED_ERROR_MESSAGE)

    def _loop(self, task: Task) -> None:
        tools = {name: tool for name in task.agent.allowed_tools if (tool := get_tool(name))}
        specs = [ToolSpec(t.name, t.description, t.parameters_schema()) for t in tools.values()]
        workspace = self._workspace(task)
        while True:
            steps = self.steps.for_task(task.id)
            if sum(s.kind == StepKind.ASSISTANT_MESSAGE for s in steps) >= self.settings.max_agent_steps:
                limit = self.settings.max_agent_steps
                self._finish(task, TaskStatus.FAILED, error=f"The agent reached the limit of {limit} steps.")
                return
            turn = self.provider.next_turn(build_transcript(task, workspace.name, steps), specs)
            self._add_step(
                task, kind=StepKind.ASSISTANT_MESSAGE, status=StepStatus.DONE, content=turn.content
            )
            if not turn.tool_calls:
                if turn.content and turn.content.strip():
                    self._finish(task, TaskStatus.COMPLETED, result=turn.content.strip())
                else:
                    self._finish(task, TaskStatus.FAILED, error="The agent finished without a summary.")
                return
            waiting = [self._handle_call(task, workspace, call, tools) for call in turn.tool_calls]
            if any(waiting):
                task.status = TaskStatus.AWAITING_APPROVAL.value
                self.db.commit()
                return

    def _handle_call(
        self, task: Task, workspace: Workspace, call: ToolCallRequest, tools: dict[str, Tool[Any]]
    ) -> bool:
        """Record and run one tool call. Returns True when the call waits for an approval."""
        step = self._add_step(
            task,
            kind=StepKind.TOOL_CALL,
            status=StepStatus.FAILED,
            tool_name=call.name,
            tool_call_id=call.id,
            arguments=call.arguments,
        )
        tool = tools.get(call.name)
        if tool is None:
            return self._fail_step(step, f"The tool '{call.name}' is not allowed for this agent.")
        if call.arguments is None:
            return self._fail_step(step, "The arguments were not valid JSON.")
        try:
            arguments = tool.parse_arguments(call.arguments)
        except ValidationError as exc:
            return self._fail_step(step, _validation_message(exc))
        if tool.requires_approval:
            step.status = StepStatus.AWAITING_APPROVAL.value
            self.approvals.add(
                ApprovalRequest(workspace_id=task.workspace_id, task_id=task.id, step_id=step.id)
            )
            self.db.commit()
            return True
        self._execute(step, tool, arguments, ToolContext(self.db, self.settings, workspace, task))
        return False

    def _apply_decisions(self, task: Task) -> bool:
        """Run approved calls and record rejected ones. Returns False if a decision is still pending."""
        decisions = {a.step_id: a for a in self.approvals.for_task(task.id)}
        workspace = self._workspace(task)
        for step in self.steps.for_task(task.id):
            if step.status != StepStatus.AWAITING_APPROVAL:
                continue
            approval = decisions.get(step.id)
            if approval is None or approval.status == ApprovalStatus.PENDING:
                task.status = TaskStatus.AWAITING_APPROVAL.value
                self.db.commit()
                return False
            if approval.status == ApprovalStatus.APPROVED:
                tool = get_tool(step.tool_name or "")
                if tool is None or tool.name not in task.agent.allowed_tools:
                    self._fail_step(step, "The tool is no longer allowed for this agent.")
                    continue
                context = ToolContext(self.db, self.settings, workspace, task)
                self._execute(step, tool, tool.parse_arguments(step.arguments or {}), context)
            else:
                step.status = StepStatus.REJECTED.value
                step.output = {"rejected": True, "reviewer_comment": approval.comment}
                step.finished_at = datetime.now(UTC)
                self.db.commit()
        return True

    def _execute(
        self, step: ExecutionStep, tool: Tool[Any], arguments: BaseModel, context: ToolContext
    ) -> None:
        started = time.perf_counter()
        try:
            with self.db.begin_nested():
                output = tool.execute(arguments, context)
        except ToolExecutionError as exc:
            step.status, step.error = StepStatus.FAILED.value, str(exc)
        except Exception:
            logger.exception("Tool failed", extra={"tool": tool.name, "task_id": str(context.task.id)})
            step.status, step.error = StepStatus.FAILED.value, "The tool failed unexpectedly."
        else:
            step.status, step.output, step.error = StepStatus.SUCCEEDED.value, output, None
        step.duration_ms = round((time.perf_counter() - started) * 1000)
        step.finished_at = datetime.now(UTC)
        self.db.commit()

    def _fail_step(self, step: ExecutionStep, message: str) -> bool:
        step.status, step.error, step.finished_at = StepStatus.FAILED.value, message, datetime.now(UTC)
        self.db.commit()
        return False

    def _add_step(self, task: Task, *, kind: StepKind, status: StepStatus, **fields: Any) -> ExecutionStep:
        step = self.steps.add(
            ExecutionStep(
                task_id=task.id,
                position=self.steps.next_position(task.id),
                kind=kind.value,
                status=status.value,
                finished_at=datetime.now(UTC) if kind == StepKind.ASSISTANT_MESSAGE else None,
                **fields,
            )
        )
        self.db.commit()
        return step

    def _workspace(self, task: Task) -> Workspace:
        workspace = self.db.get(Workspace, task.workspace_id)
        if workspace is None:
            raise RuntimeError(f"Workspace {task.workspace_id} disappeared during a run")
        return workspace

    def _finish(
        self, task: Task, status: TaskStatus, *, result: str | None = None, error: str | None = None
    ) -> None:
        task.status, task.result, task.error = status.value, result, error
        task.finished_at = datetime.now(UTC)
        self.db.commit()
