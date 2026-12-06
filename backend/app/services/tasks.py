import uuid
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import ConflictError, NotFoundError, PermissionDeniedError, ValidationFailedError
from app.models.enums import MANAGER_ROLES, ApprovalStatus, MemberRole, StepStatus, TaskStatus
from app.models.task import Task
from app.models.workspace import WorkspaceMember
from app.repositories.agents import AgentRepository
from app.repositories.tasks import ApprovalRepository, StepRepository, TaskRepository
from app.schemas.tasks import ApprovalBrief, StepOut, TaskCreate, TaskDetail, TaskSummary

CANCELLABLE_STATUSES = frozenset({TaskStatus.QUEUED, TaskStatus.AWAITING_APPROVAL})


class TaskService:
    def __init__(self, db: Session, settings: Settings) -> None:
        self.db = db
        self.settings = settings
        self.tasks = TaskRepository(db)

    def get(self, workspace_id: uuid.UUID, task_id: uuid.UUID) -> Task:
        task = self.tasks.get(workspace_id, task_id)
        if task is None:
            raise NotFoundError("Task not found")
        return task

    def submit(self, membership: WorkspaceMember, request: TaskCreate) -> Task:
        agent = AgentRepository(self.db).get(membership.workspace_id, request.agent_id)
        if agent is None:
            raise NotFoundError("Agent not found")
        if not agent.is_active:
            raise ConflictError("This agent is archived and cannot take new tasks", code="agent_archived")
        if len(request.input) > self.settings.max_task_input_chars:
            raise ValidationFailedError(
                f"The task input is longer than {self.settings.max_task_input_chars} characters"
            )
        task = self.tasks.add(
            Task(
                workspace_id=membership.workspace_id,
                agent_id=agent.id,
                created_by_id=membership.user_id,
                title=request.title,
                input=request.input,
                status=TaskStatus.QUEUED.value,
            )
        )
        self.db.commit()
        return task

    def rerun(self, membership: WorkspaceMember, task_id: uuid.UUID) -> Task:
        original = self.get(membership.workspace_id, task_id)
        request = TaskCreate(agent_id=original.agent_id, title=original.title, input=original.input)
        return self.submit(membership, request)

    def cancel(self, membership: WorkspaceMember, task_id: uuid.UUID) -> Task:
        task = self.get(membership.workspace_id, task_id)
        is_manager = MemberRole(membership.role) in MANAGER_ROLES
        if task.created_by_id != membership.user_id and not is_manager:
            raise PermissionDeniedError("Only the person who submitted the task or a manager can cancel it")
        if TaskStatus(task.status) not in CANCELLABLE_STATUSES:
            raise ConflictError(f"A {task.status} task cannot be cancelled", code="task_not_cancellable")
        now = datetime.now(UTC)
        for approval in ApprovalRepository(self.db).for_task(task.id):
            if approval.status == ApprovalStatus.PENDING:
                approval.status = ApprovalStatus.CANCELLED.value
                approval.step.status = StepStatus.CANCELLED.value
                approval.step.finished_at = now
        task.status, task.finished_at = TaskStatus.CANCELLED.value, now
        self.db.commit()
        return task

    def detail(self, task: Task) -> TaskDetail:
        approvals = {a.step_id: a for a in ApprovalRepository(self.db).for_task(task.id)}
        steps = []
        for step in StepRepository(self.db).for_task(task.id):
            approval = approvals.get(step.id)
            steps.append(
                StepOut.model_validate(step).model_copy(
                    update={"approval": ApprovalBrief.model_validate(approval) if approval else None}
                )
            )
        summary = TaskSummary.model_validate(task).model_dump()
        return TaskDetail(**summary, input=task.input, result=task.result, steps=steps)
