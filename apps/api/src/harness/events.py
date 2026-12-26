"""Durable events are the common transport for CLI, HTTP and WebSocket clients."""

import json
from datetime import UTC, datetime
from uuid import uuid4

import aiosqlite

from .constants.events import RETENTION


# Resolve the next sequence in the INSERT itself, under the SQLite writer lock.
async def append(db: aiosqlite.Connection, identifier: str, kind: str, message: str) -> None:
    await db.execute(
        """INSERT INTO events SELECT ?,?,coalesce(max(sequence),0)+1,?,?,?
    FROM events WHERE execution_id=?""",
        (
            str(uuid4()),
            identifier,
            datetime.now(UTC).isoformat(),
            kind,
            json.dumps({"message": message}),
            identifier,
        ),
    )
    await db.execute(
        """DELETE FROM events WHERE execution_id=? AND sequence<=
    (SELECT max(sequence)-? FROM events WHERE execution_id=?)""",
        (identifier, RETENTION, identifier),
    )
