import json
import os
import sqlite3
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

import aiosqlite

from .domain import Execution, HarnessError
from .safety import redact
from .schemas import Report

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

    async def list_executions(self, limit: int, *, active: bool = False) -> list[dict[str, object]]:
        return await history(self.path, limit, active)

    async def get_execution(self, identifier: str) -> dict[str, object]:
        rows = await history(self.path, 1, identifier=identifier)
        if not rows:
            raise HarnessError("Unknown execution ID; see snx history")
        return rows[0]

    async def save(self, execution: Execution, report: Report, *, create: bool = False) -> None:
        async with database(self.path) as db:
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
            await db.commit()
