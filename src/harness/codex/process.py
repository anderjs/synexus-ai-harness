import asyncio
import os
import signal


async def stop(proc: asyncio.subprocess.Process) -> None:
    try:
        os.killpg(proc.pid, signal.SIGTERM)
        await asyncio.sleep(0.2)
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    await proc.wait()


async def drain(stream: asyncio.StreamReader) -> None:
    # Always consume stderr to prevent backpressure; never retain raw credentials.
    while await stream.read(64 * 1024):
        pass


def child_environment() -> dict[str, str]:
    """Use local Codex authentication, never forward harness or ClickUp credentials."""
    return {
        name: value
        for name, value in os.environ.items()
        if not name.startswith(("SNX_", "GIT_", "CLICKUP_"))
    }
