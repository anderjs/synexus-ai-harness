"""Stable report fields shared by execution, persistence and CLI consumers."""

from typing import TypedDict

from ..domain import Status


class ExecutionIdentity(TypedDict):
    pid: int
    task_id: str
    execution_id: str
    branch: str
    head: str
    repository_path: str
    model: str | None
    existing_files: list[str]
    validation: str
    human_review_required: bool
    task_completed: bool


class Report(ExecutionIdentity, total=False):
    status: Status
    exit_code: int
    agent_duration_ms: int
    agent_succeeded: bool
    summary: str
    error_code: str
    error_message: str
    diff_stats: dict[str, str]
    file_status: dict[str, str]
    changed_files: list[str]
    attribution: str


class Preview(TypedDict):
    dry_run: bool
    configuration: dict[str, object]
    eligible: bool
    locked: bool
    blocked_by_dirty_tree: bool
    context: str
