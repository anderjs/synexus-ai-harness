"""Process-owned jobs outlive HTTP requests. SQLite arbitrates duplicate starts."""

import asyncio
from collections.abc import Awaitable, Callable

from .domain import HarnessError
from .history import Journal
from .workflow import Workflow


class ExecutionJobs:
    def __init__(
        self,
        store: Journal,
        provider: str,
        resolve: Callable[[str], str],
        flow: Callable[[str], Awaitable[Workflow]],
    ) -> None:
        self.store = store
        self.provider = provider
        self.resolve = resolve
        self.flow = flow
        self.jobs: set[asyncio.Task[None]] = set()
        self.pending: dict[str, asyncio.Future[str]] = {}

    async def start(self, task_id: str, plan: bool, key: str, repository_id: str = "local") -> str:
        known = await self.store.lookup(key)
        if known:
            row = await self.store.get_execution(known)
            if (
                row["repository_path"] != self.resolve(repository_id)
                or row["task_id"] != task_id
                or (row["execution_mode"] == "PLAN") != plan
            ):
                raise HarnessError("Idempotency key already used for another request")
            return known
        if key in self.pending:
            await asyncio.shield(self.pending[key])
            return await self.start(task_id, plan, key, repository_id)
        ready = asyncio.get_running_loop().create_future()
        self.pending[key] = ready
        job = asyncio.create_task(self._run(task_id, plan, key, ready, repository_id))
        self.jobs.add(job)
        job.add_done_callback(self.jobs.discard)
        return await asyncio.shield(ready)

    async def _run(
        self, task_id: str, plan: bool, key: str, ready: asyncio.Future[str], repository_id: str
    ) -> None:
        try:
            flow = await self.flow(repository_id)
            journal = Journal(self.store.path, provider=self.provider)
            journal.request_key = key
            flow.store = journal
            flow.created = ready.set_result
            await flow.run(task_id, plan=plan)
        except asyncio.CancelledError:
            ready.cancel()
            raise
        except (HarnessError, ValueError, OSError, TimeoutError) as exc:
            if not ready.done():
                ready.set_exception(exc)
            else:
                raise
        finally:
            self.pending.pop(key, None)
            if not ready.done():
                ready.set_exception(HarnessError("Execution failed before startup"))

    async def close(self) -> None:
        for job in self.jobs:
            job.cancel()
        await asyncio.gather(*self.jobs, return_exceptions=True)
