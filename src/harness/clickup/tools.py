import json

import jsonschema
from mcp.types import CallToolResult, TextContent, Tool

from ..domain import AuthenticationError, CapabilityError, HarnessError
from .schemas import mapping
from .session import Session

MAX_DISCOVERY_PAGES = 50


async def discover(session: Session) -> dict[str, Tool]:
    tools: dict[str, Tool] = {}
    cursor = None
    for _ in range(MAX_DISCOVERY_PAGES):
        page = await session.list_tools(cursor=cursor)
        for tool in page.tools:
            tools[tool.name] = tool
        cursor = page.next_cursor
        if not cursor:
            return tools
    raise CapabilityError("Too many MCP tool pages")


def validate(tool: Tool | None, name: str, args: dict[str, str]) -> None:
    if not tool:
        raise CapabilityError(f"Enable the {name} MCP tool")
    schema = tool.input_schema
    props = mapping(schema.get("properties", {}))
    try:
        jsonschema.validate(args, schema)
        if not args.keys() <= props.keys():
            raise ValueError
    except (ValueError, jsonschema.ValidationError, jsonschema.SchemaError):
        raise CapabilityError(
            f"Incompatible {name} input schema; check tool permissions and configuration"
        )


def decode(result: CallToolResult) -> dict[str, object]:
    if result.is_error:
        detail = " ".join(b.text for b in result.content if isinstance(b, TextContent)).lower()
        if "429" in detail or "rate limit" in detail:
            raise HarnessError("ClickUp rate limited; try later")
        if "401" in detail or "unauthorized" in detail:
            raise AuthenticationError("Run snx auth clickup")
        if "403" in detail or "forbidden" in detail:
            raise CapabilityError("Check ClickUp workspace and task permissions")
        raise CapabilityError(
            "ClickUp rejected operation; check task ID, permissions and rate limits"
        )
    if result.structured_content is not None:
        return mapping(result.structured_content)
    for block in result.content:
        if isinstance(block, TextContent):
            try:
                return mapping(json.loads(block.text))
            except ValueError:
                continue
    raise CapabilityError("ClickUp did not return supported JSON; inspect MCP output schema")
