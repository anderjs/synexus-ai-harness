import asyncio

from pydantic import BaseModel, ValidationError

from ..safety import redact
from .process import drain


class Item(BaseModel):
    type: str
    text: str = ""


class Event(BaseModel):
    type: str
    item: Item | None = None


async def read_summary(stream: asyncio.StreamReader, limit: int) -> str:
    summary = ""
    complete = False
    try:
        async for line in stream:
            event = Event.model_validate_json(line)
            if event.type == "item.completed" and event.item and event.item.type == "agent_message":
                summary = redact(event.item.text)[:limit]
            if event.type == "turn.completed":
                complete = True
            if event.type in ("turn.failed", "error"):
                complete = False
    except (ValidationError, ValueError):
        await drain(stream)
        return ""
    return summary if complete else ""
