import shutil
import sys

from .domain import HarnessError
from .workflow import Workflow


async def doctor(flow: Workflow) -> dict[str, str]:
    cfg = flow.cfg
    checks = {
        "configuration": "OK",
        "python": "OK" if sys.version_info[:2] == (3, 13) else "FAIL: use Python 3.13",
        "git": shutil.which("git") or "FAIL: install Git",
    }
    try:
        state = await flow.inspect(cfg.repository)
        checks["repository"] = str(cfg.repository.path)
        checks["branch"] = state.branch
    except (OSError, ValueError) as exc:
        checks["repository"] = f"FAIL: {exc}"
    try:
        with flow.acquire("doctor", False):
            checks["lock"] = "OK"
    except (OSError, ValueError) as exc:
        checks["lock"] = f"FAIL: {exc}"
    try:
        await flow.store.list_executions(0)
        checks["sqlite"] = "OK"
    except HarnessError:
        checks["sqlite"] = "FAIL: check database path and permissions"
    for label, check in (("codex", flow.agent.check), ("clickup", flow.tasks.check)):
        try:
            checks[label] = await check()
        except (HarnessError, OSError, TimeoutError) as exc:
            checks[label] = f"FAIL: {exc or 'timeout'}"
    return checks
