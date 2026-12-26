"""Build the public report and reconcile agent success with observed changes."""

import os
from pathlib import Path

from .domain import AgentError, Execution, HarnessError, RepositoryError, Result, Status
from .ports import Inspector
from .schemas.reports import Report
from .settings import Repository
from .snapshots import Snapshot


def initial_report(execution: Execution, state: Snapshot, path: Path, model: str | None) -> Report:
    return {
        "pid": os.getpid(),
        "task_id": execution.task.id,
        "execution_id": execution.id,
        "branch": state.branch,
        "head": state.head,
        "repository_path": str(path),
        "model": model,
        "existing_files": sorted(state.files),
        "validation": "NOT_VERIFIED",
        "human_review_required": True,
        "task_completed": False,
    }


def record_result(report: Report, result: Result) -> None:
    succeeded = result.code == 0 and bool(result.summary)
    report.update(
        exit_code=result.code,
        agent_duration_ms=result.duration_ms,
        summary=result.summary,
        agent_succeeded=succeeded,
    )
    if not succeeded:
        raise AgentError("Agent failed or returned incomplete output; inspect repository")


async def reconcile(
    inspect: Inspector,
    repo: Repository,
    before: Snapshot,
    report: Report,
    target: Status,
    *,
    plan: bool,
) -> Status:
    try:
        after = await inspect(repo, False)
        changes = before.compare(after, read_only=plan)
        report["diff_stats"] = {
            name: after.diff_stats[name]
            for name in changes.paths
            if name not in before.files and name in after.diff_stats
        }
        report["file_status"] = {name: after.files.get(name, "")[:2] for name in changes.paths}
        report.update(changed_files=changes.paths, attribution="unknown")
        if changes.unexpected:
            raise RepositoryError(
                "Unexpected repository or pre-existing file changes; inspect manually"
            )
    except (OSError, ValueError) as exc:
        report.update(
            error_code="REPOSITORY",
            error_message=(str(exc) if isinstance(exc, HarnessError) else "Post-inspection failed"),
        )
        if target == Status.SUCCEEDED:
            return Status.BLOCKED
    return target
