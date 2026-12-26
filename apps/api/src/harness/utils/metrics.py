from ..schemas.workspace import Metrics


def summarize(rows: list[dict[str, object]], available: int | None) -> Metrics:
    times = [r["duration_ms"] for r in rows if isinstance(r["duration_ms"], int)]
    return Metrics(
        total=len(rows),
        successful=sum(r["status"] == "SUCCEEDED" for r in rows),
        failed=sum(r["status"] in ("FAILED", "TIMED_OUT", "INTERRUPTED") for r in rows),
        active=sum(not r["finished_at"] and r["status"] != "INTERRUPTED" for r in rows),
        average_ms=sum(times) / len(times) if times else None,
        available=available,
    )
