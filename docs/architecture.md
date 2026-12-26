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
| Interfaces and report/preview shapes | `ports.py`, `schemas/reports.py` |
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

## Full-stack boundaries

```mermaid
flowchart LR
  Vue[Vue + Pinia + Vue Query] --> Vite[Local gateway]
  Vite --> HTTP[FastAPI + WebSocket]
  HTTP --> Service[Local service]
  Service --> W[Workflow]
  CLI[Typer] --> W
  W --> MCP[ClickUp MCP]
  W --> Git[Inspector and POSIX locks]
  W --> Codex[Codex CLI]
  W --> DB[SQLite journal and events]
  HTTP --> DB
```

Python lives in apps/api/src/harness. HTTP and CLI share bootstrap, policy,
workflow and journal. The server owns asynchronous jobs independently of sockets.
SQLite user_version 1 adds events, request identities, cancellations and preferences
without replacing existing execution rows. The web client in apps/web/src uses
Vue Query for server data, Pinia for preferences and Vue Router for navigation
and filters. Test fixtures never enter the production bundle.

## Responsibility boundaries

Each web feature owns its views and the following collaborators where needed:

- `schemas/` validates wire data and defines inferred types. `constants/` holds
  stable choices and display configuration, not reactive state.
- `utils/` projects data without fetching or mutating stores.
- `queries.ts` defines reads; `api.ts` isolates mutation requests. Shared HTTP
  and query policy carry cancellation and keep filtered lists under their resource key.
- `composables/` binds queries, mutations, routing and UI state to views. Shared
  repository selection reads the Pinia key and the Vue Query cache, not a copied record.
- Vue components own markup, accessibility and local element focus. The generic
  dialog forwards focus events without knowing about the command palette.

On the API, `http.py` maps routes and `middleware.py` enforces HTTP session and
error handling. `service.py` resolves configured workspaces; `jobs.py` owns
in-flight admissions and shutdown. `schemas/` owns response and report shapes,
`utils/` projects task and metric data, `constants/` owns event and origin policy,
and `migrations.py` owns SQLite schema upgrades independently of event appends.
