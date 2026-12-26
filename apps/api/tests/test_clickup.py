import json
from contextlib import asynccontextmanager

import pytest
from mcp.types import CallToolResult, ListToolsResult, TextContent, Tool

from harness import clickup
from harness.clickup import schemas, session, tools
from harness.domain import AuthenticationError, CapabilityError, HarnessError
from harness.settings import ClickUp


class FakeSession:
    async def list_tools(self, *, cursor=None):
        names = {
            "clickup_search": [],
            "clickup_get_task": ["task_id"],
            "clickup_update_task": ["task_id", "status"],
            "clickup_create_task_comment": ["task_id", "comment_text"],
        }
        return ListToolsResult(
            tools=[
                Tool(
                    name=name,
                    input_schema={
                        "type": "object",
                        "properties": {k: {"type": "string"} for k in keys},
                        "required": keys,
                    },
                )
                for name, keys in names.items()
            ]
        )

    async def call_tool(self, name, arguments):
        data = {
            "id": "abc",
            "name": "Title",
            "description": "Task",
            "status": {"status": "ready for ai"},
        }
        if name == "clickup_search":
            data = {"results": [{"type": "task", "id": "abc"}]}
        return CallToolResult(content=[TextContent(type="text", text=json.dumps(data))])


async def test_session():
    @asynccontextmanager
    async def connect(*args):
        yield FakeSession()

    provider = clickup.Provider(
        ClickUp(update_status=True, publish_report=True), session_factory=connect
    )
    assert "clickup_update_task" in await provider.check()
    assert (await provider.search("Ready for AI", 1))[0].id == "abc"
    await provider.update("abc", "In Review")
    await provider.comment("abc", "report")
    with pytest.raises(CapabilityError):
        await provider.update("abc", "Done")


async def test_auth(monkeypatch):
    monkeypatch.delenv("SNX_OAUTH_KEY", raising=False)
    provider = clickup.Provider(ClickUp())
    with pytest.raises(AuthenticationError):
        await provider.check()
    with pytest.raises(CapabilityError):
        await provider.comment("abc", "message")
    with pytest.raises(CapabilityError):
        await provider.update("abc", "In Progress")


def test_invalid():
    with pytest.raises(CapabilityError):
        tools.validate(None, "missing", {})
    with pytest.raises(CapabilityError):
        tools.validate(Tool(name="x", input_schema={"type": "object"}), "x", {"status": "test"})
    with pytest.raises(CapabilityError):
        tools.decode(CallToolResult(content=[]))
    with pytest.raises(CapabilityError):
        schemas.task_from({}, ClickUp())


async def test_timeout(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("SNX_OAUTH_KEY", "a" * 64)

    def timeout(*args, **kwargs):
        raise TimeoutError

    monkeypatch.setattr(session, "Client", timeout)
    with pytest.raises(HarnessError, match="timed out"):
        await clickup.Provider(ClickUp()).check()
