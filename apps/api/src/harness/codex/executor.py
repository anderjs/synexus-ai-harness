import asyncio
import time
from collections.abc import Awaitable, Callable
from pathlib import Path

from ..domain import AgentError, Result
from ..settings import Codex
from .events import read_summary
from .process import child_environment, drain, stop

MAX_EVENT_BYTES = 4 * 1024 * 1024


class Executor:
    def __init__(self, cfg: Codex, timeout: int) -> None:
        self.cfg = cfg
        self.timeout = timeout

    def command(self, plan: bool) -> list[str]:
        args = [
            self.cfg.executable,
            "exec",
            "--ignore-user-config",
            "--ephemeral",
            "--json",
            "--sandbox",
            "read-only" if plan else "workspace-write",
        ]
        if self.cfg.model:
            args.extend(["--model", self.cfg.model])
        if self.cfg.reasoning_effort:
            args.extend(["--config", f'model_reasoning_effort="{self.cfg.reasoning_effort}"'])
        if not plan:
            for option in ("exclude_tmpdir_env_var", "exclude_slash_tmp"):
                args.extend(["--config", f"sandbox_workspace_write.{option}=true"])
        return [*args, "-"]

    async def probe(self, *args: str) -> str:
        try:
            proc = await asyncio.create_subprocess_exec(
                self.cfg.executable,
                *args,
                env=child_environment(),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                start_new_session=True,
            )
        except OSError:
            raise AgentError("Install Codex CLI or check codex.executable") from None
        try:
            out, _ = await asyncio.wait_for(proc.communicate(), self.cfg.probe_timeout_seconds)
        except (TimeoutError, asyncio.CancelledError):
            await stop(proc)
            raise
        if proc.returncode:
            raise AgentError("Check Codex installation and run codex login")
        return out.decode(errors="replace").strip()

    async def check(self) -> str:
        version = await self.probe("--version")
        help_text = await self.probe("exec", "--help")
        for flag in self.command(False):
            if flag.startswith("--") and flag not in help_text:
                raise AgentError(f"Upgrade Codex: missing {flag}")
        await self.probe("login", "status")
        return version

    async def execute(
        self,
        path: Path,
        prompt: str,
        plan: bool,
        *,
        notify: Callable[[str], Awaitable[None]] | None = None,
    ) -> Result:
        start = time.monotonic()
        proc = await asyncio.create_subprocess_exec(
            *self.command(plan),
            cwd=path,
            env=child_environment(),
            start_new_session=True,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            limit=MAX_EVENT_BYTES,
        )
        if not proc.stdin or not proc.stdout or not proc.stderr:
            await stop(proc)
            raise AgentError("Cannot open Codex pipes")
        try:
            async with asyncio.timeout(self.timeout):
                proc.stdin.write(prompt.encode())
                proc.stdin.close()
                summary, _, code = await asyncio.gather(
                    read_summary(proc.stdout, self.cfg.summary_limit, notify),
                    drain(proc.stderr),
                    proc.wait(),
                )
        finally:
            if proc.returncode is None:
                await stop(proc)
        return Result(code, summary, int((time.monotonic() - start) * 1000))
