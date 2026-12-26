import asyncio
import os
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Protocol

from httpx2 import HTTPError
from mcp import Client, MCPError
from mcp.client.oauth import BrowserAuth, FileOAuthStore, OAuthError
from mcp.types import CallToolResult, ListToolsResult

from ..domain import AuthenticationError, CapabilityError, HarnessError
from ..settings import ClickUp, user_directory


class Session(Protocol):
    async def list_tools(self, *, cursor: str | None = None) -> ListToolsResult: ...
    async def call_tool(self, name: str, arguments: dict[str, object]) -> CallToolResult: ...


async def deny_browser(url: str) -> None:
    raise AuthenticationError("Run snx auth clickup to sign in")


@asynccontextmanager
async def connect(cfg: ClickUp, interactive: bool = False) -> AsyncGenerator[Session]:
    if not cfg.enabled:
        raise CapabilityError("Enable ClickUp in the local configuration")
    key = os.getenv("SNX_OAUTH_KEY", "")
    if len(key) < 32:
        raise AuthenticationError("Set a persistent SNX_OAUTH_KEY (at least 32 random characters)")
    try:
        store = FileOAuthStore(user_directory() / "oauth", encryption_key=key)
        auth = BrowserAuth(
            "SNX Harness AI",
            store=store,
            open_url=None if interactive else deny_browser,
        )
        async with (
            asyncio.timeout(
                cfg.auth_timeout_seconds if interactive else cfg.session_timeout_seconds
            ),
            Client(
                cfg.server_url, auth=auth, read_timeout_seconds=cfg.request_timeout_seconds
            ) as client,
        ):
            yield client
    except HarnessError:
        raise
    except TimeoutError:
        raise HarnessError("ClickUp timed out; check connectivity") from None
    except (
        ExceptionGroup,
        MCPError,
        OAuthError,
        OSError,
        RuntimeError,
        ValueError,
        HTTPError,
    ) as exc:
        # SDK transport task groups can wrap HTTP errors and sensitive body data.
        detail = str(exc).lower()
        if "429" in detail:
            raise HarnessError("ClickUp rate limited; try later") from None
        raise AuthenticationError(
            "ClickUp session failed; check network, permissions and snx auth clickup"
        ) from None
