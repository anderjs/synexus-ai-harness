import json
import os
import sqlite3
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

import aiosqlite

from .constants.events import LIFECYCLE
from .domain import Execution, HarnessError, Status
from .events import append
from .migrations import migrate
from .safety import redact
from .schemas.event import Event
from .schemas.reports import Report

MAX_TITLE_CHARS = 500


@asynccontextmanager
async def database(path: Path) -> AsyncGenerator[aiosqlite.Connection]:
    try:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        if not path.exists():
            path.touch(mode=0o600, exist_ok=True)
        async with aiosqlite.connect(path) as db:
            db.row_factory = aiosqlite.Row
            await db.execute("""CREATE TABLE IF NOT EXISTS executions(
            execution_id TEXT PRIMARY KEY, task_id TEXT NOT NULL, task_title TEXT,
            repository_path TEXT, branch TEXT, execution_mode TEXT, status TEXT NOT NULL,
            started_at TEXT, finished_at TEXT, duration_ms INTEGER,exit_code INTEGER,
            agent_provider TEXT,model TEXT, changed_files TEXT,result_summary TEXT,
            error_code TEXT,error_message TEXT)""")
            await migrate(db)
            yield db

    except (sqlite3.Error, OSError, json.JSONDecodeError):
        raise HarnessError(
            "Cannot access execution journal; check database path, permissions and schema"
        ) from None


def decode_record(row: dict[str, object]) -> dict[str, object]:
    report: dict[str, object] = json.loads(str(row["result_summary"] or "{}"))
    row["result_summary"] = report
    row["changed_files"] = json.loads(str(row["changed_files"] or "[]"))
    pid = report.get("pid")
    if row["finished_at"] is None and isinstance(pid, int) and pid > 0:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            row["status"] = "INTERRUPTED"
    return row


async def history(
    path: Path, limit: int, active: bool = False, identifier: str | None = None
) -> list[dict[str, object]]:
    async with database(path) as db:
        async with db.execute(
            """SELECT * FROM executions WHERE (? IS NULL OR execution_id=?)
        AND (NOT ? OR finished_at IS NULL) ORDER BY started_at DESC LIMIT ?""",
            (identifier, identifier, active, limit),
        ) as cursor:
            rows = [decode_record(dict(row)) async for row in cursor]
        return [r for r in rows if not active or r["status"] != "INTERRUPTED"]


class Journal:
    def __init__(self, path: Path, *, provider: str) -> None:
        self.provider = provider
        self.path = path
        self.request_key: str | None = None

    async def list_executions(self, limit: int, *, active: bool = False) -> list[dict[str, object]]:
        return await history(self.path, limit, active)

    async def get_execution(self, identifier: str) -> dict[str, object]:
        rows = await history(self.path, 1, identifier=identifier)
        if not rows:
            raise HarnessError("Unknown execution ID; see snx history")
        return rows[0]

    async def save(self, execution: Execution, report: Report, *, create: bool = False) -> None:
        async with database(self.path) as db:
            if create and self.request_key:
                await db.execute(
                    "INSERT INTO requests VALUES(?,?)", (self.request_key, execution.id)
                )
            if create:
                await db.execute(
                    """INSERT INTO executions(execution_id,task_id,task_title,repository_path,branch,execution_mode,status,started_at,agent_provider,model)
                VALUES(?,?,?,?,?,?,?,?,?,?)""",
                    (
                        execution.id,
                        execution.task.id,
                        redact(execution.task.title)[:MAX_TITLE_CHARS],
                        report["repository_path"],
                        report["branch"],
                        execution.mode,
                        execution.status,
                        execution.started.isoformat(),
                        self.provider,
                        report["model"],
                    ),
                )
            await db.execute(
                """UPDATE executions SET status=?,finished_at=?,duration_ms=?,exit_code=?,changed_files=?,result_summary=?,error_code=?,error_message=? WHERE execution_id=?""",
                (
                    execution.status,
                    execution.finished.isoformat() if execution.finished else None,
                    execution.duration_ms,
                    report.get("exit_code"),
                    json.dumps(report.get("changed_files", [])),
                    json.dumps(report),
                    report.get("error_code"),
                    report.get("error_message"),
                    execution.id,
                ),
            )
            if report.get("error_code") == "SYNC_FAILED":
                await append(
                    db, execution.id, "execution.sync_failed", "Remote synchronization failed"
                )
            else:
                if report.get("changed_files"):
                    await append(db, execution.id, "repository.changed", "Working tree changed")
                await append(db, execution.id, LIFECYCLE[execution.status], execution.status.value)
            await db.commit()

    async def lookup(self, key: str) -> str | None:
        async with database(self.path) as db:
            rows = await db.execute_fetchall(
                "SELECT execution_id FROM requests WHERE key=?", (key,)
            )
            return str(next(iter(rows))[0]) if rows else None

    async def emit(self, identifier: str, message: str) -> None:
        async with database(self.path) as db:
            await append(db, identifier, "execution.progress", message)
            await db.commit()

    async def events(self, identifier: str, after: int) -> list[Event]:
        async with database(self.path) as db:
            rows = await db.execute_fetchall(
                "SELECT * FROM events WHERE execution_id=? AND sequence>? ORDER BY sequence",
                (identifier, after),
            )
            return [
                Event.model_validate({**dict(row), "payload": json.loads(row["payload"])})
                for row in rows
            ]

    async def cancel(self, identifier: str) -> None:
        record = await self.get_execution(identifier)
        if record["finished_at"] or record["status"] == Status.INTERRUPTED:
            raise HarnessError("Execution is no longer active")
        async with database(self.path) as db:
            await db.execute("INSERT OR IGNORE INTO cancellations VALUES(?)", (identifier,))
            await db.commit()

    async def cancelled(self, identifier: str) -> bool:
        async with database(self.path) as db:
            return bool(
                await db.execute_fetchall(
                    "SELECT 1 FROM cancellations WHERE execution_id=?", (identifier,)
                )
            )

    async def preference(self, name: str, value: str | None = None) -> str | None:
        async with database(self.path) as db:
            if value is not None:
                await db.execute("INSERT OR REPLACE INTO preferences VALUES(?,?)", (name, value))
                await db.commit()
            rows = await db.execute_fetchall("SELECT value FROM preferences WHERE name=?", (name,))
            return str(next(iter(rows))[0]) if rows else None
