import json
import logging
import sys
from collections.abc import Mapping
from typing import Never

import structlog
import typer
from rich.console import Console
from rich.table import Table

from .settings import Logging

type Payload = str | Mapping[str, object] | list[dict[str, object]]


def show(data: Payload, machine: bool) -> None:
    if machine:
        typer.echo(json.dumps(data, ensure_ascii=True))
        return
    console = Console(markup=False, highlight=False)
    if isinstance(data, list) and data:
        rows = data
        keys = (
            ("id", "status", "title")
            if "id" in rows[0]
            else ("execution_id", "task_id", "status", "started_at")
        )
        table = Table(*keys)
        for row in rows:
            table.add_row(*(str(row[k]) for k in keys))
        console.print(table)
    else:
        console.print(data)


def fail(message: str, machine: bool, code: int = 1) -> Never:
    if machine:
        show({"error": message}, True)
    else:
        Console(stderr=True).print(message, style="red", markup=False)
    raise typer.Exit(code)


def configure_logging() -> None:
    logging.basicConfig(level=logging.WARNING, stream=sys.stderr)
    for name in ("httpx2", "httpcore", "mcp"):
        logging.getLogger(name).setLevel(logging.CRITICAL)


def log_execution(fields: Mapping[str, object], cfg: Logging) -> None:
    if "execution_id" not in fields or cfg.level not in ("DEBUG", "INFO"):
        return
    renderer = (
        structlog.processors.JSONRenderer()
        if cfg.format == "json"
        else structlog.dev.ConsoleRenderer(colors=False)
    )
    logger = structlog.wrap_logger(
        structlog.PrintLogger(file=sys.stderr), processors=[renderer]
    )
    # Explicit allowlist prevents prompts and agent messages from reaching logs.
    keys = (
        "execution_id",
        "status",
        "task_id",
        "repository_path",
        "agent_duration_ms",
        "error_code",
    )
    logger.info("execution", **{key: fields.get(key) for key in keys})
