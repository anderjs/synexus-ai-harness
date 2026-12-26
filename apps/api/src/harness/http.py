"""Authenticated loopback interface. The browser never supplies a repository path."""

import asyncio
import os
import secrets
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal
from uuid import UUID, uuid4

import uvicorn
from fastapi import (
    APIRouter,
    FastAPI,
    Header,
    Query,
    WebSocket,
    WebSocketDisconnect,
)

from .constants.server import ORIGIN
from .domain import Task
from .middleware import register_middleware
from .preferences import Preferences
from .schemas.event import Event
from .schemas.executions import Changes, PreviewResult, Record, Started
from .schemas.workspace import Integration, Metrics, RepositoryInfo
from .service import LocalService
from .settings import load, user_directory
from .utils.tasks import public_task

Limit = Annotated[int, Query(ge=1, le=200)]
Key = Annotated[UUID, Header(alias="Idempotency-Key")]


def create_app(service: LocalService, token: str) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
        yield
        await service.close()

    app = FastAPI(title="SNX Harness AI", lifespan=lifespan)
    router = APIRouter(prefix="/api/v1")
    store = service.store

    register_middleware(app, token)

    @router.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @router.get("/dashboard")
    async def dashboard() -> Metrics:
        return await service.metrics()

    @router.get("/tasks")
    async def tasks(
        status: str | None = None, limit: Limit = 100, offset: Annotated[int, Query(ge=0)] = 0
    ) -> list[Task]:
        flow = await service.flow()
        rows = await flow.tasks.search(
            status or flow.cfg.task_policy.eligible_status, offset + limit
        )
        return [public_task(t) for t in rows[offset:]]

    @router.get("/tasks/{task_id}")
    async def task(task_id: str) -> Task:
        return public_task(await (await service.flow()).tasks.get(task_id))

    @router.post("/tasks/{task_id}/dry-run")
    async def preview(task_id: str, repository_id: str = "local") -> PreviewResult:
        result = await (await service.flow(repository_id=repository_id)).run(task_id, dry=True)
        return PreviewResult.model_validate(result)

    @router.post("/tasks/{task_id}/plan", status_code=202)
    async def plan(task_id: str, key: Key, repository_id: str = "local") -> Started:
        return Started(execution_id=await service.start(task_id, True, str(key), repository_id))

    @router.post("/tasks/{task_id}/run", status_code=202)
    async def run(task_id: str, key: Key, repository_id: str = "local") -> Started:
        return Started(execution_id=await service.start(task_id, False, str(key), repository_id))

    @router.get("/executions")
    async def executions(
        limit: Limit = 100, offset: Annotated[int, Query(ge=0)] = 0
    ) -> list[Record]:
        return [
            Record.model_validate(r) for r in (await store.list_executions(limit + offset))[offset:]
        ]

    @router.get("/executions/{identifier}")
    async def execution(identifier: UUID) -> Record:
        return Record.model_validate(await store.get_execution(str(identifier)))

    @router.get("/executions/{identifier}/changes")
    async def changes(identifier: UUID) -> Changes:
        row = await execution(identifier)
        return Changes.model_validate(
            {
                "observed": row.changed_files,
                "diff_stats": row.result_summary.get("diff_stats", {}),
                "existing": row.result_summary.get("existing_files", []),
                "status": row.result_summary.get("file_status", {}),
            }
        )

    @router.get("/executions/{identifier}/events")
    async def events(identifier: UUID, after: int = 0) -> list[Event]:
        return await store.events(str(identifier), after)

    @router.post("/executions/{identifier}/cancel")
    async def cancel(identifier: UUID) -> Started:
        await store.cancel(str(identifier))
        return Started(execution_id=str(identifier))

    @router.get("/repositories")
    async def repositories() -> list[RepositoryInfo]:
        return [await service.repository(key) for key in ["local", *service.base.repositories]]

    @router.get("/repositories/{repository_id}/status")
    async def repository(repository_id: str) -> RepositoryInfo:
        return await service.repository(repository_id)

    @router.get("/settings")
    async def settings() -> Preferences:
        return await service.settings()

    @router.patch("/settings")
    async def update(patch: Preferences) -> Preferences:
        return await service.settings(patch)

    @router.get("/integrations/{provider}/status")
    async def integration(provider: Literal["codex", "clickup"]) -> Integration:
        return await service.check(provider)

    @router.post("/integrations/clickup/{action}")
    async def clickup(action: Literal["connect", "test"]) -> Integration:
        return await service.check("clickup", action == "connect")

    @router.websocket("/ws/executions/{identifier}")
    async def stream(socket: WebSocket, identifier: UUID, after: int = 0) -> None:
        if socket.headers.get("origin") != ORIGIN or not secrets.compare_digest(
            socket.headers.get("x-snx-session", "").encode(), token.encode()
        ):
            await socket.close(code=1008)
            return
        await socket.accept()
        try:
            while True:
                for event in await store.events(str(identifier), after):
                    await socket.send_json(event.model_dump(mode="json"))
                    after = event.sequence
                try:
                    await asyncio.wait_for(socket.receive_text(), 0.5)
                except TimeoutError:
                    continue
        except WebSocketDisconnect:
            return

    app.include_router(router)
    return app


def serve_local(path: Path) -> None:
    directory = user_directory()
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    token = secrets.token_urlsafe(40)
    temp = directory / str(uuid4())
    with os.fdopen(os.open(temp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as file:
        file.write(token)
    temp.replace(directory / "session")
    uvicorn.run(
        create_app(LocalService(load(path)), token), host="127.0.0.1", port=8765, access_log=False
    )
