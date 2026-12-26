import asyncio
import json
import subprocess
import sys

import pytest
from typer.testing import CliRunner

from harness import main
from harness.bootstrap import compose
from harness.codex import Executor
from harness.domain import EligibilityError, HarnessError, RepositoryError, Task
from harness.history import history
from harness.locking import lock
from harness.repository import inspect_repo
from harness.settings import load


def git(path, *args):
    return subprocess.run(["git", "-C", path, *args], capture_output=True, check=True).stdout


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    for k in list(__import__("os").environ):
        if k.startswith(("SNX_", "GIT_")):
            monkeypatch.delenv(k)
    path = tmp_path / "target"
    path.mkdir()
    git(path, "init", "-b", "main")
    git(path, "config", "user.email", "test@example.invalid")
    git(path, "config", "user.name", "Test")
    (path / "file").write_text("initial")
    git(path, "add", "file")
    git(path, "commit", "-m", "fixture")
    main.config.parent.mkdir()
    main.config.write_text(
        "repository: {path: ../target, expected_branch: main}\ncodex: {executable: "
        + str(tmp_path / "agent")
        + "}"
    )
    return path


class Tasks:
    def __init__(self):
        self.status = "Ready for AI"
        self.writes = []

    async def get(self, identifier):
        return Task(identifier, "Title", self.status, "token=secretvalue")

    async def search(self, status, limit):
        return [await self.get("t")]

    async def check(self):
        return "OK"

    async def update(self, identifier, status):
        self.writes.append(status)
        if status == "In Review":
            raise HarnessError("sync error")
        self.status = status

    async def comment(self, identifier, message):
        self.writes.append(message)


def script(path, body):
    file = path.parent / "agent"
    file.write_text(f"#!{sys.executable}\nimport sys,time,pathlib\n" + body)
    file.chmod(0o700)


@pytest.fixture
def flow(repo):
    script(
        repo,
        """if "--help" in sys.argv:
 print("--ignore-user-config --ephemeral --json --sandbox --config --model")
elif "--version" in sys.argv: print("test")
elif "--json" in sys.argv:
 assert "secretvalue" not in sys.stdin.read()
 if "workspace-write" in sys.argv: pathlib.Path("new").write_text("ok")
 print('{"type":"item.completed","item":{"type":"agent_message","text":"ok"}}')
 print('{"type":"turn.completed"}')
""",
    )
    f = compose(load(main.config))
    f.tasks = Tasks()
    return f


async def test_git(repo, flow):
    cfg = flow.cfg.repository
    assert (await inspect_repo(cfg)).files == {}
    (repo / "file").write_text("stage")
    git(repo, "add", "file")
    (repo / "file").write_text("unstaged")
    (repo / "a b").write_text("unknown")
    with pytest.raises(RepositoryError):
        await flow.run("t")
    report = await flow.run("t", plan=True)
    assert report["existing_files"] == ["a b", "file"]
    assert git(repo, "show", ":file") == b"stage"
    assert (repo / "file").read_text() == "unstaged"
    assert report["changed_files"] == []
    cfg.expected_branch = "other"
    with pytest.raises(RepositoryError):
        await inspect_repo(cfg)


async def test_conflict(repo, flow):
    git(repo, "switch", "-c", "other")
    (repo / "file").write_text("other")
    git(repo, "commit", "-am", "other")
    git(repo, "switch", "main")
    (repo / "file").write_text("main")
    git(repo, "commit", "-am", "main")
    with pytest.raises(subprocess.CalledProcessError):
        git(repo, "merge", "other")
    with pytest.raises(RepositoryError, match="conflicts"):
        await flow.run("t")


async def test_sync(flow):
    flow.cfg.clickup.update_status = True
    report = await flow.run("t")
    assert report["status"] == "SUCCEEDED"
    assert report["changed_files"] == ["new"]
    assert report["error_code"] == "SYNC_FAILED"
    assert flow.tasks.writes == ["In Progress", "In Review"]
    rows = await history(flow.cfg.persistence.database_path, 2)
    assert len(rows) == 1 and rows[0]["exit_code"] == 0 and rows[0]["finished_at"]
    with pytest.raises(EligibilityError):
        await flow.run("t")


async def test_dry(repo, flow):
    (repo.parent / "agent").unlink()
    result = await flow.run("t", dry=True)
    assert "secretvalue" not in result["context"]
    assert not flow.cfg.persistence.database_path.exists()
    assert not flow.tasks.writes
    assert not git(repo, "status", "--porcelain")


@pytest.mark.parametrize("body,expected", [("sys.exit(9)", 9), ("print('invalid')", 0)])
async def test_bad_output(repo, flow, body, expected):
    script(repo, body)
    result = await flow.agent.execute(repo, "prompt", True)
    assert not result.summary and result.code == expected


async def test_timeout_cancel(repo, flow):
    script(repo, "time.sleep(20)")
    agent = Executor(flow.cfg.codex, 0.05)
    with pytest.raises(TimeoutError):
        await agent.execute(repo, "x", True)
    with pytest.raises(asyncio.CancelledError), lock(repo, "reader", 3):
        task = asyncio.create_task(flow.agent.execute(repo, "x", False))
        await asyncio.sleep(0.1)
        task.cancel()
        await task
    with lock(repo, "writer"):
        pass


def test_cli(flow, monkeypatch):
    monkeypatch.setattr("harness.dispatch.compose", lambda *_: flow)
    runner = CliRunner()
    assert runner.invoke(main.app, ["--help"]).exit_code == 0
    for args in [
        ["doctor"],
        ["tasks"],
        ["task", "t"],
        ["plan", "t"],
        ["run", "t", "--dry-run"],
        ["run", "t"],
        ["history"],
        ["status"],
    ]:
        result = runner.invoke(main.app, [*args, "--json"])
        assert result.exit_code == 0, (args, result.output, result.exception)
        json.loads(result.stdout)
    assert runner.invoke(main.app, ["inspect", "missing", "--json"]).exit_code == 1


async def test_interruption(flow):
    from harness.domain import Execution

    task = await flow.tasks.get("t")
    execution = Execution(task, False)
    dead = await asyncio.to_thread(
        subprocess.run,
        [sys.executable, "-c", "import os;print(os.getpid())"],
        capture_output=True,
        check=True,
    )
    await flow.store.save(
        execution,
        {
            "pid": int(dead.stdout),
            "branch": "main",
            "repository_path": str(flow.cfg.repository.path),
            "model": None,
        },
        create=True,
    )
    path = flow.cfg.persistence.database_path
    assert (await history(path, 1))[0]["status"] == "INTERRUPTED"
    assert not await history(path, 1, True)


async def test_plan_unexpected(flow, repo):
    script(
        repo,
        """if "--help" in sys.argv: print("--ignore-user-config --ephemeral --json --sandbox --config --model")
elif "--json" in sys.argv:
 pathlib.Path("unexpected").write_text("external")
 print('{"type":"item.completed","item":{"type":"agent_message","text":"ok"}}')
 print('{"type":"turn.completed"}')
""",
    )
    result = await flow.run("t", plan=True)
    assert result["status"] == "BLOCKED"
    assert result["attribution"] == "unknown"
    assert result["changed_files"] == ["unexpected"]
    assert (repo / "unexpected").read_text() == "external"


@pytest.mark.parametrize("cancel", [True, False])
async def test_failure_cleanup(repo, flow, cancel):
    script(
        repo,
        """if "--help" in sys.argv: print("--ignore-user-config --ephemeral --json --sandbox --config --model")
elif "--json" in sys.argv: time.sleep(20)
""",
    )
    flow.agent.timeout = 10 if cancel else 0.1
    task = asyncio.create_task(flow.run("t"))
    db = flow.cfg.persistence.database_path
    if cancel:
        async with asyncio.timeout(10):
            while (
                not db.exists()
                or not (rows := await history(db, 1, True))
                or rows[0]["status"] != "RUNNING"
            ):
                await asyncio.sleep(0.05)
        await asyncio.sleep(0.3)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    else:
        await task
    with lock(repo, "next"):
        row = (await history(db, 1))[0]
        assert row["status"] == ("CANCELLED" if cancel else "TIMED_OUT")
        assert row["finished_at"]


async def test_rename_delete(repo, flow):
    git(repo, "mv", "file", "file renamed")
    state = await inspect_repo(flow.cfg.repository)
    assert set(state.files) == {"file", "file renamed"}
    (repo / "file renamed").unlink()
    state = await inspect_repo(flow.cfg.repository)
    assert "D" in state.files["file renamed"][:2]


def test_init(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()
    assert runner.invoke(main.app, ["init"]).exit_code == 0
    main.config.write_text("custom")
    assert runner.invoke(main.app, ["init"]).exit_code == 0
    assert main.config.read_text() == "custom"
    assert runner.invoke(main.app, ["doctor", "--json"]).exit_code == 2


def test_commands(flow):
    flow.cfg.codex.model = "example"
    flow.cfg.codex.reasoning_effort = "high"
    plan = flow.agent.command(True)
    run = flow.agent.command(False)
    assert "read-only" in plan and "workspace-write" not in plan
    assert "workspace-write" in run and "example" in run
    assert 'model_reasoning_effort="high"' in run
    assert plan[-1] == run[-1] == "-"
