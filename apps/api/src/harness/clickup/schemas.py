from pydantic import TypeAdapter, ValidationError

from ..domain import CapabilityError, Task
from ..settings import ClickUp


def mapping(value: object) -> dict[str, object]:
    try:
        return TypeAdapter(dict[str, object]).validate_python(value)
    except ValidationError:
        raise CapabilityError("Expected a JSON object from ClickUp") from None


def label(value: object, key: str) -> str:
    if isinstance(value, str):
        return value
    return str(mapping(value).get(key) or "")


class OutsideScope(CapabilityError):
    """The provider returned an item from a different configured list."""


def task_from(data: dict[str, object], cfg: ClickUp) -> Task:
    if "task" in data:
        data = mapping(data["task"])
    if cfg.list_ids and label(data.get("list"), "id") not in cfg.list_ids:
        raise OutsideScope("Task outside configured lists")
    if (
        cfg.workspace_id
        and str(data.get("team_id") or data.get("workspace_id")) != cfg.workspace_id
    ):
        raise CapabilityError("Cannot verify task workspace")
    title = data.get("name")
    status = label(data.get("status"), "status")
    if not data.get("id") or not isinstance(title, str) or not title or not status:
        raise CapabilityError("Task response missing id, name or status")
    priority = data.get("priority")
    location = data.get("list")
    return Task(
        str(data["id"]),
        title,
        status,
        str(data.get("description") or data.get("text_content") or ""),
        priority=label(priority, "priority") if priority else None,
        list_name=label(location, "name") if location else None,
        updated=str(data["date_updated"]) if data.get("date_updated") else None,
    )


def task_ids(data: dict[str, object]) -> list[str]:
    try:
        rows = TypeAdapter(list[dict[str, object]]).validate_python(data.get("results"))
    except ValidationError:
        raise CapabilityError("Unsupported search response; expected JSON results") from None
    return [str(row["id"]) for row in rows if row.get("type") == "task" and row.get("id")]
