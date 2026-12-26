from ..domain import Status

RETENTION = 500
LIFECYCLE = {
    Status.PENDING: "execution.created",
    Status.PLANNING: "execution.started",
    Status.RUNNING: "execution.started",
    Status.SUCCEEDED: "execution.completed",
    Status.FAILED: "execution.failed",
    Status.CANCELLED: "execution.cancelled",
    Status.TIMED_OUT: "execution.timed_out",
    Status.BLOCKED: "execution.blocked",
    Status.INTERRUPTED: "execution.interrupted",
}
