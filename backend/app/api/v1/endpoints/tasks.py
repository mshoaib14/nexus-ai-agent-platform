import uuid
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Query, status

from app.api.deps import DbSession, Dispatcher, Membership, SettingsDep, limit_by_user
from app.models.enums import TaskStatus
from app.repositories.tasks import TaskRepository
from app.schemas.common import Page, PageParams, page_params
from app.schemas.tasks import TaskCreate, TaskDetail, TaskSummary
from app.services.tasks import TaskService

router = APIRouter(prefix="/workspaces/{workspace_id}/tasks", tags=["tasks"])
submit_rate_limit = Depends(limit_by_user("tasks", "rate_limit_tasks_per_minute"))


@router.post(
    "", response_model=TaskDetail, status_code=status.HTTP_202_ACCEPTED, dependencies=[submit_rate_limit]
)
def submit_task(
    request: TaskCreate,
    membership: Membership,
    db: DbSession,
    settings: SettingsDep,
    background: BackgroundTasks,
    dispatch: Dispatcher,
) -> TaskDetail:
    """Queue a task for an agent. It runs in the background; poll the task to follow its steps."""
    service = TaskService(db, settings)
    task = service.submit(membership, request)
    background.add_task(dispatch, task.id)
    return service.detail(task)


@router.get("", response_model=Page[TaskSummary])
def list_tasks(
    membership: Membership,
    db: DbSession,
    page: Annotated[PageParams, Depends(page_params)],
    status_filter: Annotated[TaskStatus | None, Query(alias="status")] = None,
    agent_id: uuid.UUID | None = None,
) -> Page[TaskSummary]:
    tasks, total = TaskRepository(db).list(
        membership.workspace_id, page, status=status_filter, agent_id=agent_id
    )
    return Page(
        items=[TaskSummary.model_validate(t) for t in tasks],
        total=total,
        limit=page.limit,
        offset=page.offset,
    )


@router.get("/{task_id}", response_model=TaskDetail)
def get_task(task_id: uuid.UUID, membership: Membership, db: DbSession, settings: SettingsDep) -> TaskDetail:
    service = TaskService(db, settings)
    return service.detail(service.get(membership.workspace_id, task_id))


@router.post("/{task_id}/cancel", response_model=TaskDetail)
def cancel_task(
    task_id: uuid.UUID, membership: Membership, db: DbSession, settings: SettingsDep
) -> TaskDetail:
    service = TaskService(db, settings)
    return service.detail(service.cancel(membership, task_id))


@router.post(
    "/{task_id}/rerun",
    response_model=TaskDetail,
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[submit_rate_limit],
)
def rerun_task(
    task_id: uuid.UUID,
    membership: Membership,
    db: DbSession,
    settings: SettingsDep,
    background: BackgroundTasks,
    dispatch: Dispatcher,
) -> TaskDetail:
    """Submit the same input to the same agent again as a new task."""
    service = TaskService(db, settings)
    task = service.rerun(membership, task_id)
    background.add_task(dispatch, task.id)
    return service.detail(task)
