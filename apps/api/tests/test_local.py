import subprocess
import sys

import pytest

from harness.domain import Execution, Status, Task
from harness.history import history
from harness.locking import lock
from harness.settings import load


def test_config(tmp_path, monkeypatch):
    cfg = tmp_path / "local.yaml"
    cfg.write_text(
        "repository: {path: repo, expected_branch: main}\nexecution: {timeout_seconds: 12}"
    )
    monkeypatch.setenv("SNX_EXECUTION__TIMEOUT_SECONDS", "42")
    settings = load(cfg)
    assert settings.execution.timeout_seconds == 42
    assert settings.repository.path == tmp_path / "repo"
    monkeypatch.setenv("SNX_EXECUTION__TIMEOUT_SECONDS", "0")
    with pytest.raises(ValueError):
        load(cfg)


def test_lock(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    with lock(tmp_path, "a", 3), lock(tmp_path, "b", 3), lock(tmp_path, "c", 3):
        with pytest.raises(ValueError), lock(tmp_path, "d", 3):
            pytest.fail()
        child = subprocess.run(
            [
                sys.executable,
                "-c",
                "from harness.locking import lock;from pathlib import Path; lock(Path.home(),'w').__enter__()",
            ],
            check=False,
            capture_output=True,
        )
        assert b"Repository busy" in child.stderr
    with lock(tmp_path, "writer"), pytest.raises(ValueError), lock(tmp_path, "other"):
        pytest.fail()


async def test_db(tmp_path):
    for _ in range(2):
        assert await history(tmp_path / "db", 10) == []


def test_state():
    e = Execution(Task("1", "test", "ready", ""), True)
    with pytest.raises(ValueError):
        e.transition(Status.RUNNING)
    e.transition(Status.PLANNING)
    e.transition(Status.SUCCEEDED)
    with pytest.raises(ValueError):
        e.transition(Status.FAILED)
