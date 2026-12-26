# Architecture

The CLI uses one Python package, `harness`. A module is owned by the decision it
makes. Keep pure calculations with their domain rather than collecting unrelated
helpers in a shared utilities module.

| Change | Owner |
| --- | --- |
| Commands, parameters and help | `main.py` |
| Command lifecycle, progress and exit codes | `dispatch.py` |
| Rich/JSON rendering and log allowlist | `presentation.py` |
| Configuration precedence, paths and write policy | `settings.py` |
| Provider construction and prompt/lock injection | `bootstrap.py` |
| Execution states and timing | `domain.py` |
| Interfaces and report/preview shapes | `ports.py`, `schemas.py` |
| Preflight and execution order | `workflow.py`, `checks.py` |
| Repository comparison, result reconciliation, post-commit sync | `snapshots.py`, `reports.py`, `publication.py` |
| Bounded prompt generation and redaction | `context.py`, `prompts/`, `safety.py` |
| OAuth, discovery, wire mapping and task operations | `clickup/session.py`, `tools.py`, `schemas.py`, `provider.py` |
| Agent command, subprocess cleanup and JSONL decoding | `codex/executor.py`, `process.py`, `events.py` |
| Git, locking and SQLite | `repository.py`, `locking.py`, `history.py` |

The workflow depends on protocols, not concrete providers. Snapshots stay typed
in memory. JSON is a transport/storage concern. Publishing can read and update
tasks and persist a sync failure, but has no executor dependency. Adding a provider
does not require changing the execution state machine.

## Concurrency

Locks use nonblocking flock slots keyed by canonical repository path in the
current user's home. One reader holds one slot; writers require every slot.
A partial acquisition unwinds via ExitStack. PID, timestamp and UUID metadata
are diagnostic only. Kernel locks, not stale files, determine availability.
Use the same home, filesystem and reader limit for all invocations. Locks do
not coordinate other users, external editors or unrelated processes.
