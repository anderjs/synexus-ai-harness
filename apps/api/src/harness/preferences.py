"""Only these fields may be modified by a browser. Paths and executables stay local."""

from typing import Literal

from pydantic import BaseModel, Field

from .history import Journal
from .settings import Settings


class Preferences(BaseModel, extra="forbid", strict=True):
    model: str | None = Field(
        default=None, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._:/-]*$", max_length=120
    )
    reasoning_effort: Literal["low", "medium", "high"] | None = None
    timeout_seconds: int = Field(gt=0)
    max_parallel_readers: int = Field(ge=1, le=3)
    eligible_status: str = Field(min_length=1, max_length=100)
    update_status: bool
    publish_report: bool
    workspace_id: str | None = None
    list_ids: list[str]

    @classmethod
    def current(cls, cfg: Settings) -> "Preferences":
        values = {
            **cfg.execution.model_dump(),
            **cfg.clickup.model_dump(),
            **cfg.codex.model_dump(),
        }
        return cls.model_validate({key: values[key] for key in cls.model_fields})

    def apply(self, base: Settings) -> Settings:
        cfg = base.model_copy(deep=True)
        for section in (cfg.codex, cfg.execution, cfg.clickup):
            values = self.model_dump(include=set(type(section).model_fields))
            for key, value in values.items():
                setattr(section, key, value)
        return cfg


async def configured(base: Settings, store: Journal) -> Settings:
    saved = await store.preference("settings")
    return Preferences.model_validate_json(saved).apply(base) if saved else base
