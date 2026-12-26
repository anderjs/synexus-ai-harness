from pathlib import Path
from typing import Protocol

from .domain import Execution, Result, Task
from .schemas import Report
from .settings import Repository, TaskPolicy
from .snapshots import Snapshot


class RunConfiguration(Protocol):
    @property
    def repository(self) -> Repository: ...
    @property
    def task_policy(self) -> TaskPolicy: ...
    @property
    def agent_model(self) -> str | None: ...
    def preview(self) -> dict[str, object]: ...


class PublicationTasks(Protocol):
    async def get(self, identifier: str) -> Task: ...
    async def update(self, identifier: str, status: str) -> None: ...
    async def comment(self, identifier: str, message: str) -> None: ...


class Tasks(PublicationTasks, Protocol):
    async def search(self, status: str, limit: int) -> list[Task]: ...
    async def check(self) -> str: ...


class Agent(Protocol):
    async def check(self) -> str: ...
    async def execute(self, path: Path, prompt: str, plan: bool) -> Result: ...


class ExecutionWriter(Protocol):
    async def save(
        self, execution: Execution, report: Report, *, create: bool = False
    ) -> None: ...


class Store(ExecutionWriter, Protocol):
    async def list_executions(
        self, limit: int, *, active: bool = False
    ) -> list[dict[str, object]]: ...
    async def get_execution(self, identifier: str) -> dict[str, object]: ...


class Inspector(Protocol):
    async def __call__(self, repo: Repository, validate: bool = True) -> Snapshot: ...
