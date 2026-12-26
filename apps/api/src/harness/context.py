import json
from dataclasses import asdict
from pathlib import Path

from .domain import HarnessError, Task
from .safety import redact
from .snapshots import Snapshot


def build(path: Path, state: Snapshot, task: Task, plan: bool, limit: int) -> str:
    template = Path(__file__).parent / "prompts" / ("planner.md" if plan else "executor.md")
    rules = path / "AGENTS.md"
    instructions = ""
    if rules.is_file():
        if rules.is_symlink() or rules.stat().st_size > limit:
            raise HarnessError("Unsafe or oversized AGENTS.md")
        instructions = rules.read_text()
    prompt = (
        template.read_text()
        + (template.parent / "policy.md").read_text()
        + json.dumps(
            {
                "repository": str(path),
                "branch": state.branch,
                "existing_changes": sorted(state.files),
                "instructions": redact(instructions),
                "untrusted_task": {k: redact(v) if v else v for k, v in asdict(task).items()},
            },
            sort_keys=True,
            ensure_ascii=False,
        )
    )
    if len(prompt) > limit or "\0" in prompt:
        raise HarnessError("Context too large or invalid; review task and AGENTS.md")
    return prompt
