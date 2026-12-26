from pydantic import BaseModel


class Integration(BaseModel):
    connected: bool
    detail: str


class RepositoryInfo(BaseModel):
    id: str = "local"
    name: str
    path: str
    expected_branch: str
    branch: str | None = None
    changes: list[str] = []
    error: str | None = None


class Metrics(BaseModel):
    total: int
    successful: int
    failed: int
    active: int
    average_ms: float | None
    available: int | None
