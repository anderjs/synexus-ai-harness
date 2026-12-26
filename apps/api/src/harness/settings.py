from pathlib import Path
from typing import Literal, Self

import yaml
from pydantic import BaseModel, Field, TypeAdapter, model_validator
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
)

MAX_READERS = 3
DEFAULT_CONFIG = Path(".harness/config.yaml")


def user_directory() -> Path:
    return Path.home() / ".harness"


class Section(
    BaseModel,
    extra="forbid",
    str_min_length=1,
    str_strip_whitespace=True,
    validate_assignment=True,
):
    pass


class Repository(Section):
    path: Path
    expected_branch: str = Field(min_length=1)
    allow_dirty_worktree: bool = True


class Execution(Section):
    provider: Literal["codex"] = "codex"
    context_limit: int = Field(default=32000, ge=1000, le=200000)
    timeout_seconds: int = Field(default=1800, gt=0)
    max_parallel_readers: int = Field(default=MAX_READERS, ge=1, le=MAX_READERS)
    max_parallel_writers: Literal[1] = 1
    max_retries: Literal[0] = 0


class TaskPolicy(Section):
    """The harness cannot be configured to close or complete tasks."""

    eligible_status: str = "Ready for AI"
    running_status: Literal["In Progress"] = "In Progress"
    blocked_status: Literal["Blocked"] = "Blocked"
    review_status: Literal["In Review"] = "In Review"
    update_status: bool = False
    publish_report: bool = False

    @property
    def write_enabled(self) -> bool:
        return self.update_status or self.publish_report

    @property
    def allowed_statuses(self) -> tuple[str, ...]:
        return self.running_status, self.blocked_status, self.review_status


class ClickUp(TaskPolicy):
    enabled: bool = True
    auth_timeout_seconds: int = Field(default=180, gt=0)
    session_timeout_seconds: int = Field(default=45, gt=0)
    request_timeout_seconds: int = Field(default=30, gt=0)
    server_url: Literal["https://mcp.clickup.com/mcp"] = "https://mcp.clickup.com/mcp"
    workspace_id: str | None = None
    list_ids: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_policy(self) -> Self:
        if not self.enabled and self.write_enabled:
            raise ValueError("Cannot write with ClickUp disabled")
        reserved = {
            "done",
            "closed",
            *(status.casefold() for status in self.allowed_statuses),
        }
        if self.eligible_status.casefold() in reserved:
            raise ValueError("Choose a distinct eligible status")
        return self


class Codex(Section):
    summary_limit: int = Field(default=12000, gt=0, le=200000)
    probe_timeout_seconds: int = Field(default=10, gt=0)
    reasoning_effort: Literal["low", "medium", "high"] | None = None
    executable: str = "codex"
    model: str | None = Field(default=None, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._:/-]*$")


class Persistence(Section):
    database_path: Path = Path("executions.db")


class Git(Section):
    auto_commit: Literal[False] = False
    auto_push: Literal[False] = False
    allow_branch_switch: Literal[False] = False


class Harness(Section):
    name: str = "snx-harness-ai"
    environment: str = "local"


class Logging(Section):
    level: Literal["INFO", "WARNING", "ERROR", "DEBUG"] = "INFO"
    format: Literal["console", "json"] = "console"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SNX_", env_nested_delimiter="__")
    git: Git = Git()
    harness: Harness = Harness()
    logging: Logging = Logging()
    repository: Repository
    repositories: dict[str, Repository] = Field(default_factory=dict)
    execution: Execution = Execution()
    clickup: ClickUp = ClickUp()
    codex: Codex = Codex()
    persistence: Persistence = Persistence()

    @property
    def task_policy(self) -> TaskPolicy:
        return self.clickup

    @property
    def agent_model(self) -> str | None:
        return self.codex.model

    def preview(self) -> dict[str, object]:
        return self.model_dump(mode="json")

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        return env_settings, init_settings


def load(path: Path, *, model: str | None = None, timeout: int | None = None) -> Settings:
    data = TypeAdapter(dict[str, object]).validate_python(yaml.safe_load(path.read_text()))
    cfg = Settings.model_validate(data)
    if model:
        cfg.codex.model = model
    if timeout:
        cfg.execution.timeout_seconds = timeout
    base = path.resolve().parent
    cfg.repository = cfg.repository.model_copy(
        update={"path": (base / cfg.repository.path.expanduser()).resolve()}
    )
    cfg.persistence = cfg.persistence.model_copy(
        update={"database_path": (base / cfg.persistence.database_path.expanduser()).resolve()}
    )
    if "local" in cfg.repositories:
        raise ValueError("The local repository ID is reserved")
    for repo in [cfg.repository, *cfg.repositories.values()]:
        repo.path = (base / repo.path.expanduser()).resolve()
        if cfg.persistence.database_path.is_relative_to(
            repo.path
        ) or user_directory().resolve().is_relative_to(repo.path):
            raise ValueError("Keep the database and credentials outside all target repositories")
    if "/" in cfg.codex.executable:
        cfg.codex.executable = str((base / Path(cfg.codex.executable).expanduser()).resolve())
    return cfg
