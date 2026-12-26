import asyncio
from collections.abc import Awaitable, Callable, Mapping
from contextlib import nullcontext

import typer
import yaml
from rich.console import Console

from .bootstrap import compose
from .domain import HarnessError, Status
from .history import Journal
from .preferences import configured
from .presentation import Payload, configure_logging, fail, log_execution, show
from .settings import DEFAULT_CONFIG, load
from .workflow import Workflow


def dispatch(
    operation: Callable[[Workflow], Awaitable[Payload]],
    machine: bool,
    *,
    interactive: bool = False,
    model: str | None = None,
    timeout: int | None = None,
    execution: bool = False,
    diagnostics: bool = False,
) -> None:
    try:
        cfg = load(DEFAULT_CONFIG, model=model, timeout=timeout)
    except (ValueError, OSError, yaml.YAMLError):
        fail(
            "Invalid configuration; run snx init and check .harness/config.yaml",
            machine,
            2,
        )
    configure_logging()
    console = Console(stderr=True)
    try:
        with console.status("Working…") if console.is_terminal and not machine else nullcontext():

            async def invoke() -> Payload:
                effective = (
                    await configured(
                        cfg, Journal(cfg.persistence.database_path, provider=cfg.execution.provider)
                    )
                    if cfg.persistence.database_path.exists()
                    else cfg
                )
                if model:
                    effective.codex.model = model
                if timeout:
                    effective.execution.timeout_seconds = timeout
                return await operation(compose(effective, interactive))

            data = asyncio.run(invoke())
    except KeyboardInterrupt:
        fail("Cancelled; inspect history and local changes", machine, 130)
    except HarnessError as exc:
        fail(str(exc), machine)
    except (
        OSError,
        ValueError,
        TimeoutError,
        RuntimeError,
        ExceptionGroup,
    ) as exc:
        fail(
            f"{type(exc).__name__}: check configuration, permissions and provider responses",
            machine,
        )
    show(data, machine)
    if not isinstance(data, Mapping):
        return
    if execution:
        log_execution(data, cfg.logging)
        if (
            data.get("error_code")
            or data.get("blocked_by_dirty_tree")
            or data.get("status") in (Status.FAILED, Status.BLOCKED, Status.TIMED_OUT)
        ):
            raise typer.Exit(1)
    if diagnostics and any(str(value).startswith("FAIL:") for value in data.values()):
        raise typer.Exit(1)
