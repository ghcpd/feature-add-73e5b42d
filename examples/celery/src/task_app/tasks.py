import dataclasses
import enum
import time
from datetime import datetime, timedelta, timezone

from celery import shared_task
from celery import Task
from flask import current_app


class TaskPriority(enum.IntEnum):
    """Priority levels for task execution ordering."""

    LOW = 0
    NORMAL = 1
    HIGH = 2
    CRITICAL = 3


@dataclasses.dataclass
class TaskResult:
    """Structured container for task results with metadata.

    Provides a uniform envelope for all task outputs, carrying the computed
    data alongside execution metadata such as priority, timestamps, and
    elapsed duration.
    """

    data: object
    priority: int = TaskPriority.NORMAL
    created_at: str = dataclasses.field(default_factory=lambda: "")
    task_name: str = ""
    duration_seconds: float = 0.0

    def __post_init__(self) -> None:
        if not self.created_at:
            self.created_at = datetime.now(timezone.utc).isoformat()

    def to_dict(self) -> dict[str, object]:
        return {
            "data": self.data,
            "priority": self.priority,
            "priority_label": TaskPriority(self.priority).name,
            "created_at": self.created_at,
            "task_name": self.task_name,
            "duration_seconds": self.duration_seconds,
        }


def _get_default_priority() -> TaskPriority:
    """Read the default task priority from Flask app config, if available."""
    try:
        app = current_app._get_current_object()
        return TaskPriority(
            app.config.get("CELERY_DEFAULT_TASK_PRIORITY", TaskPriority.NORMAL)
        )
    except RuntimeError:
        return TaskPriority.NORMAL


def _measure_duration(start: float) -> timedelta:
    """Calculate elapsed time since *start* as a timedelta."""
    return timedelta(seconds=time.monotonic() - start)


@shared_task(ignore_result=False)
def add(a: int, b: int) -> dict[str, object]:
    start = time.monotonic()
    computed = a + b
    elapsed = _measure_duration(start)
    priority = _get_default_priority()
    result = TaskResult(
        data=computed,
        priority=priority,
        task_name="add",
        duration_seconds=elapsed.total_seconds(),
    )
    return result.to_dict()


@shared_task()
def block() -> None:
    time.sleep(5)


@shared_task(bind=True, ignore_result=False)
def process(self: Task, total: int) -> dict[str, object]:
    start = time.monotonic()
    priority = _get_default_priority()
    for i in range(total):
        self.update_state(state="PROGRESS", meta={"current": i + 1, "total": total})
        time.sleep(1)

    elapsed = _measure_duration(start)
    result = TaskResult(
        data={"current": total, "total": total},
        priority=priority,
        task_name="process",
        duration_seconds=elapsed.total_seconds(),
    )
    return result.to_dict()


@shared_task(ignore_result=False)
def multiply(a: int, b: int) -> dict[str, object]:
    """Multiply two numbers, returning a structured result."""
    start = time.monotonic()
    computed = a * b
    elapsed = _measure_duration(start)
    priority = _get_default_priority()
    result = TaskResult(
        data=computed,
        priority=priority,
        task_name="multiply",
        duration_seconds=elapsed.total_seconds(),
    )
    return result.to_dict()
