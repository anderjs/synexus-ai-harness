# SNX Harness AI

Run an engineering task in a local Git checkout using ClickUp MCP and an authenticated
Codex CLI. One command runs one task. There is no daemon, automatic retry, commit,
push, deployment or task completion.

```mermaid
flowchart LR
  CLI[Typer + Rich] --> W[Execution workflow]
  W --> T[Task provider] --> M[ClickUp MCP / OAuth]
  W --> L[POSIX repository lock]
  W --> G[Git snapshots]
  W --> A[Agent executor] --> C[Codex CLI]
  W --> J[Execution journal] --> S[(SQLite)]
```

## Getting started

Use macOS or Linux, Python 3.13, uv, Git, an existing trusted checkout with a
commit, a browser for OAuth and a current Codex CLI. Run from this project:

```sh
uv sync --dev
uv run snx --help
uv run snx init
```

Edit `.harness/config.yaml`. Set `repository.path` to an **absolute Git root**
and `repository.expected_branch` to the exact active branch. The generated
path is a placeholder. See [configuration](docs/configuration.md).

Authenticate Codex with `codex login` if needed. Store a random encryption key in
your password manager and export it as `SNX_OAUTH_KEY` in each shell. For a first
session, the following generates a fresh key without echoing it. **Do not regenerate
it** on subsequent starts: losing it requires reauthorization.

```sh
export SNX_OAUTH_KEY="$(openssl rand -hex 32)"
uv run snx auth clickup
uv run snx doctor
uv run snx tasks --status "Ready for AI" --limit 10 --json
```

Select the intended workspace in the OAuth browser window. Use the canonical
task ID, not a custom display ID. Review task text and the target before execution.
The plan and implementation commands may consume Codex quota.

```sh
TASK_ID='replace-with-canonical-id'
uv run snx task "$TASK_ID"
uv run snx run "$TASK_ID" --dry-run
uv run snx plan "$TASK_ID"
uv run snx run "$TASK_ID"
uv run snx history --limit 20
uv run snx inspect 'replace-with-execution-uuid' --json
```

## CLI

| Command | Behavior |
| --- | --- |
| `--help`, `--version`, `init` | Local discovery and non-overwriting setup |
| `auth clickup` | Interactive OAuth and capability discovery |
| `doctor` | Local checks plus non-interactive Codex and MCP checks |
| `tasks [--status TEXT] [--limit N]`, `task ID` | Authenticated reads |
| `plan ID` | Read-only Codex analysis; no ClickUp writes |
| `run ID --dry-run` | Read task, lock and inspect Git, preview context; no agent, journal or remote writes |
| `run ID` | Eligible task, exclusive lock, workspace-write sandbox |
| `status`, `history [--limit N]`, `inspect UUID` | Local active, recent and detailed reports |

Use `--json` on commands for automation. Diagnostic logs go to stderr. Plan/run
accept `--model` and `--timeout` in seconds. Exit codes: 0 success, 1 operational
failure or blocked execution, 2 configuration/usage, 130 interrupted.

## Safety and troubleshooting

- Only use trusted checkouts, local binaries and repository configuration. No
  sandbox guarantees that untrusted task instructions are harmless. Review diffs.
- Dirty trees block implementation by default. **`--allow-dirty` grants explicit
  permission to edit in that dirty checkout**, not per-file protection. If prior
  edits change the report is blocked, but nothing is rolled back. Prefer clean trees.
- A busy checkout, conflict or branch mismatch needs manual attention. Never delete
  lock files to force entry. After a crash check for orphan processes first.
- For OAuth errors verify key, workspace and permissions, then rerun authentication.
  A schema error requires checking the current MCP tools. Search filters only the
  first returned page and can return fewer than the requested number.
- For missing Codex flags upgrade the CLI. This version requires JSONL events,
  ephemeral sessions, ignore-user-config and sandbox selection. No API key fallback.
- `SUCCEEDED` is agent success, **not validation**. On `SYNC_FAILED`, reconcile
  ClickUp manually; do not rerun the implementation. Live provider interoperability
  requires separate authenticated testing.

See [architecture](docs/architecture.md) and [execution lifecycle](docs/execution-lifecycle.md).

## Development

```sh
uv sync --dev
uv run pytest
uv run pytest --cov=harness
uv run ruff check .
uv run ruff format --check .
uv run pyright
```

Tests use disposable repositories and provider doubles, not live quotas.
