# SNX Harness AI

Local engineering console, API and CLI for ClickUp MCP tasks and Codex CLI.
Plan in a read-only sandbox, inspect changes, run an eligible task on a clean
checkout and review the resulting journal. No worktrees, clones, automated
commits, retries or deployments.

## Quick start

Use macOS or Linux, Git, Python 3.13, uv, Node 24 and pnpm 12.11.2. Run these
commands from the workspace root. No provider credentials are needed to see
the disconnected dashboard.

```sh
pnpm install --frozen-lockfile
uv sync --project apps/api --dev
uv run --project apps/api snx init
pnpm dev
```

Open [the console](http://127.0.0.1:5173). Use this exact loopback address, not
localhost. Ctrl+C stops both processes. The initial local configuration points
to a placeholder. Replace `repository.path` and `repository.expected_branch` in
`.harness/config.yaml` before using plans or implementations. See the
[example](config/harness.example.yaml) and [configuration reference](docs/configuration.md).
Run CLI commands from the same directory as the server to share the journal.

## Authenticate and run

1. Install Codex CLI and use `codex login`. Check with `codex login status`.
2. Generate a random secret once (e.g. `openssl rand -hex 32`), store it in
   your password manager and export it as `SNX_OAUTH_KEY` **before** starting
   the server or CLI. Do not put this key in frontend variables or Git.
3. Use Settings → Connect ClickUp, or the CLI below. Choose the intended OAuth
   workspace and confirm that the required MCP tools are available. The MCP
   session in Codex is not shared. Only enable writes after checking permissions.

```sh
snx() { uv run --project apps/api snx "$@"; }
snx --version
snx --help
snx auth clickup
snx doctor
snx tasks --status "Ready for AI" --limit 10 --json
TASK_ID='replace-with-canonical-clickup-id'
snx task "$TASK_ID"
snx run "$TASK_ID" --dry-run
snx plan "$TASK_ID"
# Review the plan before allowing writes.
snx run "$TASK_ID"
snx status
snx history --limit 20
snx inspect EXECUTION_ID --json
snx cancel EXECUTION_ID
```

Dry run reads the provider and Git but never launches Codex or changes task
status. Both real modes may consume quota. Plans can inspect dirty checkouts
when configured. Implementations refuse existing edits. No automatic restoration.
The CLI uses the primary target; the console can select additional allowlisted
targets. Results are observations, not proof of authorship or validation.

## Development commands

| From workspace root | Purpose |
| --- | --- |
| `pnpm dev` | Start both local processes; initialize missing config |
| `pnpm dev:web`, `pnpm dev:api` | Start Vite or the loopback API separately |
| `pnpm build` | Production frontend assets; not a standalone API server |
| `pnpm lint`, `pnpm typecheck` | ESLint, Prettier, Ruff and strict Vue/Python types |
| `pnpm test` | Vitest and pytest |
| `pnpm --filter web exec playwright install chromium --only-shell` | Install the E2E browser |
| `pnpm test:e2e` | Playwright with test-only provider/API fixtures |
| `pnpm check` | All checks and frontend build |

Stop the development server before running E2E: Vite protects its project with
a process lock. [Backend commands](apps/api/README.md) · [Architecture](docs/architecture.md)
· [API and security](docs/api.md) · [Lifecycle](docs/execution-lifecycle.md).

## Operational limits

- Only trust this machine, its local users, installed binaries and target repositories.
  Never expose Vite or Uvicorn through a tunnel or external interface.
- Search and available-task counts use the first ClickUp search page. The console
  shows recent execution history; the API supports limit/offset. No token estimates.
- Console events are public operation summaries, not raw commands or hidden reasoning.
  Diff statistics omit source content and untracked file bodies. Review actual diffs locally.
- Locks coordinate harness processes sharing a home directory, not arbitrary editors.
  After a crash check orphan processes and the checkout. Cancellation is cooperative.
- CLI success does not prove a feature works. Review code and validations manually.
  On synchronization failure reconcile ClickUp directly instead of rerunning Codex.
- Live ClickUp OAuth, provider payloads and real Codex quota execution require
  an authenticated smoke test outside the automated suite.
