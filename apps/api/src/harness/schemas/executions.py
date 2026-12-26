from pydantic import BaseModel


class Started(BaseModel):
    execution_id: str


class Record(Started):
    task_id: str
    task_title: str
    repository_path: str
    execution_mode: str
    branch: str
    status: str
    started_at: str
    finished_at: str | None
    duration_ms: int | None
    exit_code: int | None
    agent_provider: str
    model: str | None
    changed_files: list[str]
    result_summary: dict[str, object]
    error_message: str | None
    error_code: str | None


class Changes(BaseModel):
    diff_stats: dict[str, str]
    observed: list[str]
    existing: list[str]
    status: dict[str, str]


class PreviewResult(BaseModel):
    eligible: bool
    blocked_by_dirty_tree: bool
