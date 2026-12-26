from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4


class Status(StrEnum):
    INTERRUPTED = "INTERRUPTED"
    PENDING = "PENDING"
    PLANNING = "PLANNING"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    BLOCKED = "BLOCKED"
    TIMED_OUT = "TIMED_OUT"


@dataclass(frozen=True)
class Task:
    id: str
    title: str
    status: str
    description: str
    priority: str | None = None
    list_name: str | None = None
    updated: str | None = None


@dataclass
class Execution:
    task: Task
    plan: bool
    id: str = field(default_factory=lambda: str(uuid4()), init=False)
    started: datetime = field(default_factory=lambda: datetime.now(UTC), init=False)
    status: Status = field(default=Status.PENDING, init=False)
    finished: datetime | None = field(default=None, init=False)

    @property
    def active_status(self) -> Status:
        return Status.PLANNING if self.plan else Status.RUNNING

    @property
    def mode(self) -> str:
        return "PLAN" if self.plan else "IMPLEMENT"

    @property
    def duration_ms(self) -> int | None:
        if self.finished is None:
            return None
        return int((self.finished - self.started).total_seconds() * 1000)

    def transition(self, target: Status) -> None:
        if self.finished or target == Status.PENDING:
            raise ValueError("Invalid execution transition")
        if target in (Status.PLANNING, Status.RUNNING):
            if self.status != Status.PENDING or target != self.active_status:
                raise ValueError("Invalid execution mode or repeated start")
        elif target == Status.SUCCEEDED and self.status != self.active_status:
            raise ValueError("Cannot succeed before agent execution")
        else:
            self.finished = datetime.now(UTC)
        self.status = target


class HarnessError(Exception):
    """Only safe, actionable messages may cross this boundary."""


class CapabilityError(HarnessError):
    pass


class AuthenticationError(HarnessError):
    pass


class AgentError(HarnessError):
    pass


class RepositoryError(HarnessError, ValueError):
    pass


class EligibilityError(HarnessError):
    pass


@dataclass(frozen=True)
class Result:
    code: int
    summary: str
    duration_ms: int
