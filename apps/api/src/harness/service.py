"""Compose the configured workspace for local API operations."""

from collections.abc import Callable
from typing import Literal

from .bootstrap import compose
from .domain import HarnessError
from .history import Journal, history
from .jobs import ExecutionJobs
from .preferences import Preferences, configured
from .safety import redact
from .schemas.workspace import Integration, Metrics, RepositoryInfo
from .settings import Settings
from .utils.metrics import summarize
from .workflow import Workflow


class LocalService:
    def __init__(self, cfg: Settings, factory: Callable[[Settings, bool], Workflow] = compose):
        self.base = cfg
        self.factory = factory
        self.store = Journal(cfg.persistence.database_path, provider=cfg.execution.provider)
        self.executions = ExecutionJobs(
            self.store,
            cfg.execution.provider,
            lambda key: str(self.select(key).repository.path),
            lambda key: self.flow(repository_id=key),
        )

    def select(self, repository_id: str) -> Settings:
        cfg = self.base.model_copy(deep=True)
        if repository_id != "local":
            if repository_id not in cfg.repositories:
                raise HarnessError("Choose a configured repository")
            cfg.repository = cfg.repositories[repository_id]
        return cfg

    async def flow(self, interactive: bool = False, repository_id: str = "local") -> Workflow:
        return self.factory(await configured(self.select(repository_id), self.store), interactive)

    async def settings(self, patch: Preferences | None = None) -> Preferences:
        if patch:
            patch.apply(self.base)
            await self.store.preference("settings", patch.model_dump_json())
        return Preferences.current(await configured(self.base, self.store))

    async def repository(self, repository_id: str = "local") -> RepositoryInfo:
        flow = await self.flow(repository_id=repository_id)
        repo = flow.cfg.repository
        info = RepositoryInfo(
            id=repository_id,
            name=repo.path.name,
            path=str(repo.path),
            expected_branch=repo.expected_branch,
        )
        try:
            state = await flow.inspect(repo, False)
            info.branch = state.branch
            info.changes = sorted(state.files)
            await flow.inspect(repo)
        except (OSError, HarnessError) as exc:
            info.error = str(exc) if isinstance(exc, HarnessError) else "Repository unavailable"
        return info

    async def check(
        self, provider: Literal["codex", "clickup"], interactive: bool = False
    ) -> Integration:
        flow = await self.flow(interactive)
        try:
            detail = await (flow.tasks if provider == "clickup" else flow.agent).check()
            result = Integration(connected=True, detail=redact(detail))
        except (HarnessError, OSError, TimeoutError) as exc:
            result = Integration(
                connected=False,
                detail=str(exc) if isinstance(exc, HarnessError) else "Connection failed",
            )
        await self.store.preference(provider, result.model_dump_json())
        return result

    async def metrics(self) -> Metrics:
        rows = await history(self.store.path, -1)
        flow = await self.flow()
        try:
            available = len(await flow.tasks.search(flow.cfg.task_policy.eligible_status, 200))
        except HarnessError:
            available = None
        return summarize(rows, available)

    async def start(self, task_id: str, plan: bool, key: str, repository_id: str = "local") -> str:
        return await self.executions.start(task_id, plan, key, repository_id)

    async def close(self) -> None:
        await self.executions.close()
