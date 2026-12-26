import asyncio

import pytest

from harness.codex.events import read_summary
from harness.codex.process import child_environment
from harness.domain import HarnessError, RepositoryError
from harness.history import history
from harness.locking import lock
from harness.settings import MAX_READERS, load
from harness.snapshots import Snapshot


@pytest.mark.parametrize("plan,unexpected", [(True, True), (False, False)])
def test_comparison_policy(plan, unexpected):
    before = Snapshot("head", "index", "main", {"user": "before"})
    after = Snapshot("head", "index", "main", {"user": "before", "new": "added"})
    diff = before.compare(after, read_only=plan)
    assert diff.paths == ["new"]
    assert diff.unexpected is unexpected


@pytest.mark.parametrize(
    "after",
    [
        Snapshot("other", "index", "main", {"user": "before"}),
        Snapshot("head", "other", "main", {"user": "before"}),
        Snapshot("head", "index", "other", {"user": "before"}),
        Snapshot("head", "index", "main", {"user": "modified"}),
        Snapshot("head", "index", "main", {}),
    ],
)
def test_protected_changes(after):
    before = Snapshot("head", "index", "main", {"user": "before"})
    assert before.compare(after, read_only=False).unexpected


def test_invalid_lock_count(tmp_path):
    with pytest.raises(RepositoryError), lock(tmp_path, "invalid", MAX_READERS + 1):
        pytest.fail()


def test_adapter_overrides(tmp_path, monkeypatch):
    cfg = tmp_path / "config.yaml"
    cfg.write_text("repository: {path: target, expected_branch: main}\ncodex: {summary_limit: 22}")
    monkeypatch.setenv("SNX_CODEX__SUMMARY_LIMIT", "14")
    monkeypatch.setenv("SNX_CLICKUP__SESSION_TIMEOUT_SECONDS", "12")
    monkeypatch.setenv("SNX_EXECUTION__TIMEOUT_SECONDS", "120")
    settings = load(cfg, timeout=42)
    assert settings.execution.timeout_seconds == 42
    assert settings.clickup.session_timeout_seconds == 12
    assert settings.codex.summary_limit == 14
    monkeypatch.setenv("SNX_CLICKUP__SESSION_TIMEOUT_SECONDS", "0")
    with pytest.raises(ValueError):
        load(cfg)


def test_child_environment(monkeypatch):
    for key in ["SNX_OAUTH_KEY", "CLICKUP_TOKEN", "GIT_DIR"]:
        monkeypatch.setenv(key, "private")
    assert not {"SNX_OAUTH_KEY", "CLICKUP_TOKEN", "GIT_DIR"}.intersection(child_environment())


async def test_redact_before_truncation():
    stream = asyncio.StreamReader()
    stream.feed_data(
        b'{"type":"item.completed","item":{"type":"agent_message","text":"sk-secretpayload"}}\n{"type":"turn.completed"}\n'
    )
    stream.feed_eof()
    assert await read_summary(stream, 4) == "[RED"


async def test_database_failure_translation(tmp_path):
    path = tmp_path / "not-a-directory"
    path.write_text("private")
    with pytest.raises(HarnessError, match="journal"):
        await history(path / "db", 1)
