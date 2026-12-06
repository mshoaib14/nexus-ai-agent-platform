"""Entry points that run agent tasks outside the request that created them."""

import logging
import uuid

from app.agents.orchestration.runner import AgentRunner
from app.agents.providers.base import AgentProvider
from app.agents.providers.factory import build_provider
from app.core.config import get_settings
from app.db.session import get_session_factory
from app.models.task import Task
from app.repositories.tasks import TaskRepository

logger = logging.getLogger(__name__)

INTERRUPTED_MESSAGE = "The run was interrupted by a server restart. Use 'Run again' to retry it."


def process_task(task_id: uuid.UUID, provider: AgentProvider | None = None) -> None:
    """Claim a queued task and run it. Safe to call twice: only one call wins the claim."""
    settings = get_settings()
    with get_session_factory()() as db:
        if not TaskRepository(db).claim(task_id):
            logger.info("Task is not queued; skipping", extra={"task_id": str(task_id)})
            return
        task = db.get(Task, task_id)
        if task is None:
            return
        AgentRunner(db, settings, provider or build_provider(settings)).run(task)


def fail_interrupted_tasks() -> None:
    with get_session_factory()() as db:
        failed = TaskRepository(db).fail_interrupted(INTERRUPTED_MESSAGE)
    if failed:
        logger.warning("Marked interrupted tasks as failed", extra={"count": failed})
