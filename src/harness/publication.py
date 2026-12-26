"""Publish only after the terminal execution has been committed locally."""

from .domain import EligibilityError, Execution, HarnessError, Status
from .ports import ExecutionWriter, PublicationTasks
from .schemas import Report
from .settings import TaskPolicy


async def publish_result(
    tasks: PublicationTasks,
    cfg: TaskPolicy,
    store: ExecutionWriter,
    execution: Execution,
    report: Report,
) -> None:
    try:
        if cfg.update_status:
            current = await tasks.get(execution.task.id)
            if current.status.casefold() != cfg.running_status.casefold():
                raise EligibilityError("Remote status changed; synchronize manually")
            await tasks.update(
                execution.task.id,
                (
                    cfg.review_status
                    if execution.status == Status.SUCCEEDED
                    else cfg.blocked_status
                ),
            )
        if cfg.publish_report:
            await tasks.comment(
                execution.task.id,
                f"Execution {execution.id}: {execution.status}. Validation not verified. Human review required.",
            )
    except (HarnessError, TimeoutError) as exc:
        report.update(
            error_code="SYNC_FAILED",
            error_message=f"{type(exc).__name__}: sync manually; do not rerun",
        )
        await store.save(execution, report)
