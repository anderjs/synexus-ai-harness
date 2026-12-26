import fcntl
import json
import os
from collections.abc import Generator
from contextlib import ExitStack, contextmanager
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

from .domain import RepositoryError
from .settings import MAX_READERS, user_directory


# Kernel-owned slots survive stale metadata; a writer needs all three.
@contextmanager
def lock(path: Path, execution_id: str, readers: int = 0) -> Generator[None]:
    if not 0 <= readers <= MAX_READERS:
        raise RepositoryError("Invalid reader slot count")
    directory = (
        user_directory() / "locks" / sha256(os.fsencode(path.resolve())).hexdigest()
    )
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    with ExitStack() as stack:
        for index in range(readers or MAX_READERS):
            handle = stack.enter_context((directory / str(index)).open("a+"))
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                if readers:
                    continue
                raise RepositoryError("Repository busy") from None
            handle.truncate(0)
            json.dump(
                {
                    "pid": os.getpid(),
                    "execution_id": execution_id,
                    "time": datetime.now(UTC).isoformat(),
                },
                handle,
            )
            handle.flush()
            if readers:
                break
        else:
            if readers:
                raise RepositoryError("Reader limit reached")
        yield
