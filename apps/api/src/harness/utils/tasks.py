from ..domain import Task
from ..safety import redact


def public_task(task: Task) -> Task:
    return Task(
        task.id,
        redact(task.title),
        task.status,
        redact(task.description),
        task.priority,
        task.list_name,
        task.updated,
    )
