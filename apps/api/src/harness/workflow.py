import asyncio
from collections.abc import Awaitable, Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass

from .domain import (
    EligibilityError,
    Execution,
    HarnessError,
    RepositoryError,
    Result,
    Status,
    Task,
)
from .ports import Agent, Inspector, RunConfiguration, Store, Tasks
from .publication import publish_result
from .reports import initial_report, reconcile, record_result
from .schemas.reports import Preview, Report
from .snapshots import Snapshot


@dataclass
class Workflow:
    cfg: RunConfiguration
    prompt: Callable[[Execution, Snapshot], Awaitable[str]]
    tasks: Tasks
    agent: Agent
    store: Store
    inspect: Inspector
    acquire: Callable[[str, bool], AbstractContextManager[None]]
    created: Callable[[str], None] | None = None

    async def eligible(self, identifier: str, plan: bool) -> Task:
        task = await self.tasks.get(identifier)
        if not plan and task.status.casefold() != self.cfg.task_policy.eligible_status.casefold():
            raise EligibilityError("Task is not eligible for implementation")
        return task

    async def run(
        self,
        identifier: str,
        *,
        plan: bool = False,
        dry: bool = False,
    ) -> Report | Preview:
        repo = self.cfg.repository
        await self.inspect(repo)
        task = await self.eligible(identifier, plan)
        execution = Execution(task, plan)
        with self.acquire(execution.id, plan):
            if task != await self.eligible(identifier, plan):
                raise EligibilityError("Task changed while acquiring lock")
            state = await self.inspect(repo)
            blocked = not plan and bool(state.files)
            if dry:
                prompt = await self.prompt(execution, state)
                return {
                    "dry_run": True,
                    "configuration": self.cfg.preview(),
                    "eligible": True,
                    "locked": True,
                    "blocked_by_dirty_tree": blocked,
                    "context": prompt,
                }
            if blocked:
                raise RepositoryError(
                    "Local edits detected. Implementation requires a clean working tree."
                )
            await self.agent.check()
            if not plan and self.cfg.task_policy.write_enabled:
                await self.tasks.check()
            report = initial_report(execution, state, repo.path, self.cfg.agent_model)
            await self.store.save(execution, report, create=True)
            if self.created:
                self.created(execution.id)
            await self.perform(execution, state, report)
            return report

    async def perform(self, execution: Execution, state: Snapshot, report: Report) -> None:
        repo = self.cfg.repository
        cfg = self.cfg.task_policy
        target = Status.FAILED
        started = False
        try:
            prompt = await self.prompt(execution, state)
            execution.transition(execution.active_status)
            await self.store.save(execution, report)
            if not execution.plan and cfg.update_status:
                await self.tasks.update(execution.task.id, cfg.running_status)
            started = True
            if state != await self.inspect(repo):
                raise RepositoryError("Repository changed during preparation")
            result = await self.execute_agent(execution, prompt)
            record_result(report, result)
            target = Status.SUCCEEDED
        except asyncio.CancelledError:
            target = Status.CANCELLED
            report.update(error_code="CANCELLED", error_message="Interrupted by user")
        except TimeoutError:
            target = Status.TIMED_OUT
            report.update(error_code="TIMEOUT", error_message="Agent exceeded timeout")
        except (HarnessError, OSError, ValueError) as exc:
            if isinstance(exc, RepositoryError):
                target = Status.BLOCKED
            report.update(
                error_code=type(exc).__name__,
                error_message=(
                    str(exc)
                    if isinstance(exc, HarnessError)
                    else "Check local files and executable"
                ),
            )
        finally:
            target = await reconcile(self.inspect, repo, state, report, target, plan=execution.plan)
            execution.transition(target)
            report["status"] = target
            await self.store.save(execution, report)
        if started and not execution.plan:
            await publish_result(self.tasks, self.cfg.task_policy, self.store, execution, report)
        if target == Status.CANCELLED:
            raise asyncio.CancelledError

    async def execute_agent(self, execution: Execution, prompt: str) -> Result:
        async def progress(message: str) -> None:
            await self.store.emit(execution.id, message)

        if await self.store.cancelled(execution.id):
            raise asyncio.CancelledError
        job = asyncio.create_task(
            self.agent.execute(self.cfg.repository.path, prompt, execution.plan, notify=progress)
        )
        try:
            while not job.done():
                await asyncio.wait({job}, timeout=0.35)
                if not job.done() and await self.store.cancelled(execution.id):
                    job.cancel()
            return await job
        finally:
            if not job.done():
                job.cancel()
                await asyncio.gather(job, return_exceptions=True)
