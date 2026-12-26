import aiosqlite


async def migrate(db: aiosqlite.Connection) -> None:
    version = next(iter(await db.execute_fetchall("PRAGMA user_version")))[0]
    if version > 1:
        raise ValueError("Database is newer than this harness")
    if version == 0:
        await db.executescript("""
        BEGIN IMMEDIATE;
        CREATE INDEX IF NOT EXISTS recent ON executions(started_at DESC);
        CREATE TABLE IF NOT EXISTS events(
            event_id TEXT PRIMARY KEY,execution_id TEXT NOT NULL,sequence INTEGER NOT NULL,
            timestamp TEXT NOT NULL,type TEXT NOT NULL,payload TEXT NOT NULL,
            UNIQUE(execution_id,sequence));
        CREATE TABLE IF NOT EXISTS cancellations(execution_id TEXT PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS preferences(name TEXT PRIMARY KEY,value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS requests(key TEXT PRIMARY KEY, execution_id TEXT UNIQUE);
        PRAGMA user_version=1;
        COMMIT;
        """)
