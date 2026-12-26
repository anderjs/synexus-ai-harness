from collections.abc import Callable
from contextlib import AbstractAsyncContextManager

from ..domain import CapabilityError, Task
from ..settings import ClickUp
from .schemas import OutsideScope, task_from, task_ids
from .session import Session, connect
from .tools import decode, discover, validate

type SessionFactory = Callable[[ClickUp, bool], AbstractAsyncContextManager[Session]]
GET_TASK = "clickup_get_task"
SEARCH = "clickup_search"
UPDATE_TASK = "clickup_update_task"
COMMENT = "clickup_create_task_comment"


class Provider:
    def __init__(
        self,
        cfg: ClickUp,
        interactive: bool = False,
        *,
        session_factory: SessionFactory = connect,
    ) -> None:
        self.sessions = session_factory
        self.cfg = cfg
        self.interactive = interactive

    async def check(self) -> str:
        async with self.sessions(self.cfg, self.interactive) as session:
            tools = await discover(session)
            required = {
                GET_TASK: {"task_id": "example"},
                SEARCH: {},
            }
            if self.cfg.update_status:
                required[UPDATE_TASK] = {
                    "task_id": "example",
                    "status": self.cfg.running_status,
                }
            if self.cfg.publish_report:
                required[COMMENT] = {
                    "task_id": "example",
                    "comment_text": "report",
                }
            for name, args in required.items():
                if self.cfg.workspace_id:
                    args["workspace_id"] = self.cfg.workspace_id
                validate(tools.get(name), name, args)
            return ", ".join(required)

    async def _call(self, name: str, **args: str) -> dict[str, object]:
        async with self.sessions(self.cfg, False) as session:
            tools = await discover(session)
            tool = tools.get(name)
            if self.cfg.workspace_id:
                args["workspace_id"] = self.cfg.workspace_id
            validate(tool, name, args)
            return decode(await session.call_tool(name, dict(args)))

    async def get(self, identifier: str) -> Task:
        task = task_from(await self._call(GET_TASK, task_id=identifier), self.cfg)
        if task.id != identifier:
            raise CapabilityError("ClickUp returned another task; use the canonical ID")
        return task

    async def search(self, status: str, limit: int) -> list[Task]:
        data = await self._call(SEARCH)
        tasks: list[Task] = []
        for identifier in task_ids(data):
            try:
                task = await self.get(identifier)
            except OutsideScope:
                continue
            if task.status.casefold() == status.casefold():
                tasks.append(task)
            if len(tasks) >= limit:
                break
        return tasks

    async def update(self, identifier: str, status: str) -> None:
        if not self.cfg.update_status or status not in self.cfg.allowed_statuses:
            raise CapabilityError("Status write not authorized")
        await self._call(UPDATE_TASK, task_id=identifier, status=status)

    async def comment(self, identifier: str, message: str) -> None:
        if not self.cfg.publish_report:
            raise CapabilityError("Comment write not authorized")
        await self._call(COMMENT, task_id=identifier, comment_text=message)
