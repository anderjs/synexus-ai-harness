import asyncio

from .clickup import Provider
from .codex import Executor
from .context import build
from .domain import Execution
from .history import Journal
from .locking import lock
from .repository import inspect_repo
from .settings import Settings
from .snapshots import Snapshot
from .workflow import Workflow


def compose(cfg: Settings, interactive: bool = False) -> Workflow:
    async def prompt(execution: Execution, state: Snapshot) -> str:
        return await asyncio.to_thread(
            build,
            cfg.repository.path,
            state,
            execution.task,
            execution.plan,
            cfg.execution.context_limit,
        )

    return Workflow(
        cfg=cfg,
        prompt=prompt,
        tasks=Provider(cfg.clickup, interactive),
        agent=Executor(cfg.codex, cfg.execution.timeout_seconds),
        store=Journal(cfg.persistence.database_path, provider=cfg.execution.provider),
        inspect=inspect_repo,
        acquire=lambda identifier, plan: lock(
            cfg.repository.path,
            identifier,
            cfg.execution.max_parallel_readers if plan else 0,
        ),
    )
