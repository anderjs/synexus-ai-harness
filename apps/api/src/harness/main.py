from dataclasses import asdict
from importlib.metadata import version as package_version
from pathlib import Path
from typing import Annotated

import typer

from .checks import doctor as check_environment
from .dispatch import dispatch
from .presentation import fail, show
from .settings import DEFAULT_CONFIG as config
from .workflow import Workflow

app = typer.Typer(no_args_is_help=True, pretty_exceptions_enable=False)
auth = typer.Typer()
app.add_typer(auth, name="auth")

Json = Annotated[bool, typer.Option("--json")]
Limit = Annotated[int, typer.Option(min=1, max=200)]


@app.callback(invoke_without_command=True)
def root(version: bool = typer.Option(False, "--version", is_eager=True)) -> None:
    if version:
        typer.echo(f"snx {package_version('snx-harness-ai')}")
        raise typer.Exit()


@app.command(help="Create a local configuration without overwriting existing files.")
def init(machine: Json = False) -> None:
    try:
        config.parent.mkdir(mode=0o700, exist_ok=True)
        with config.open("x") as f:
            f.write(Path(__file__).with_name("defaults.yaml").read_text())
        show({"created": str(config)}, machine)
    except FileExistsError:
        show({"preserved": str(config)}, machine)
    except OSError:
        fail("Cannot create .harness/config.yaml; check permissions", machine)


@auth.command("clickup")
def authenticate(machine: Json = False) -> None:
    dispatch(lambda flow: flow.tasks.check(), machine, interactive=True)


@app.command(help="Check Git, locks, database, Codex login and ClickUp capabilities.")
def doctor(machine: Json = False) -> None:
    dispatch(check_environment, machine, diagnostics=True)


@app.command(help="List matching tasks from ClickUp search.")
def tasks(status: str | None = None, limit: Limit = 20, machine: Json = False) -> None:
    async def search(flow: Workflow) -> list[dict[str, object]]:
        return [
            asdict(task)
            for task in await flow.tasks.search(
                status or flow.cfg.task_policy.eligible_status, limit
            )
        ]

    dispatch(search, machine)


@app.command(help="Read one ClickUp task by canonical ID.")
def task(task_id: str, machine: Json = False) -> None:
    async def get(flow: Workflow) -> dict[str, object]:
        return asdict(await flow.tasks.get(task_id))

    dispatch(get, machine)


@app.command(help="Run Codex in a read-only sandbox.")
def plan(
    task_id: str,
    machine: Json = False,
    model: str | None = None,
    timeout: int = typer.Option(0, min=0),
) -> None:
    dispatch(
        lambda flow: flow.run(task_id, plan=True),
        machine,
        model=model,
        timeout=timeout,
        execution=True,
    )


@app.command(help="Implement an eligible task, or preview with --dry-run.")
def run(
    task_id: str,
    dry_run: bool = False,
    machine: Json = False,
    model: str | None = None,
    timeout: int = typer.Option(0, min=0),
) -> None:
    dispatch(
        lambda flow: flow.run(task_id, dry=dry_run),
        machine,
        model=model,
        timeout=timeout,
        execution=True,
    )


@app.command(help="Show recent executions.")
def history(limit: Limit = 20, machine: Json = False) -> None:
    dispatch(lambda flow: flow.store.list_executions(limit), machine)


@app.command(help="List active executions.")
def status(machine: Json = False) -> None:
    dispatch(lambda flow: flow.store.list_executions(200, active=True), machine)


@app.command(help="Show a persisted execution report.")
def inspect(execution_id: str, machine: Json = False) -> None:
    dispatch(lambda flow: flow.store.get_execution(execution_id), machine)


@app.command()
def cancel(execution_id: str, machine: Json = False) -> None:
    async def request(flow: Workflow) -> dict[str, object]:
        await flow.store.cancel(execution_id)
        return {"requested": execution_id}

    dispatch(request, machine)


@app.command()
def serve() -> None:
    """Start the authenticated loopback API."""
    from .http import serve_local

    serve_local(config)
