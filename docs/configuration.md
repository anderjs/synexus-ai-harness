# Configuration

Run from the harness directory. A single ignored `.harness/config.yaml` describes
one checkout. Merge the repository block from `config/repositories.example.yaml`
into the main file, or start with `config/harness.example.yaml`. The original
tracked agents, harness and repositories YAML files are not runtime configuration.
Relative paths are based on the loaded YAML directory, not the target directory.

CLI model and timeout > exported variables (e.g. `SNX_EXECUTION__TIMEOUT_SECONDS=900`)
> YAML > model defaults. No automatic dotenv loading. Unknown keys fail validation.
The default database is `.harness/executions.db`; keep it outside the checkout.
The maximum is three readers and one writer. Retries and automatic Git mutations
are rejected. Context size is counted in characters, default 32000.

ClickUp uses the [official endpoint](https://developer.clickup.com/docs/connect-an-ai-assistant-to-clickups-mcp-server)
through the Python SDK's Streamable HTTP client. BrowserAuth handles discovery,
registration, browser callback and refresh. FileOAuthStore uses an encryption key
of at least 32 random characters from SNX_OAUTH_KEY and a per-user database under
~/.harness/oauth. Never commit the key or share that directory. Codex MCP login
is separate. Normal commands do not initiate an interactive login.

Quote workspace and list IDs as strings. Configure workspace_id for multiple
workspaces. Scope checks fail closed if task identity cannot be verified.
Only compatible JSON task data and search results are consumed. Tool discovery
and argument validation precede calls; there is no REST fallback.
See [available tools](https://developer.clickup.com/docs/mcp-tools).
Writes require independent update_status and publish_report switches. Fixed
targets are In Progress, Blocked and In Review; verify these exist before opting in.
The report comment contains execution metadata, not agent text or file contents.

Use the local Codex login. The harness probes version, exec help and login status,
sends prompts on stdin and parses JSONL. It omits the user config to avoid inheriting
extra integrations. Model availability and reasoning levels depend on your account.
See [non-interactive mode](https://developers.openai.com/codex/noninteractive/).

## Adapter limits

Configure ClickUp browser sign-in, session and request deadlines separately with
`clickup.auth_timeout_seconds`, `session_timeout_seconds` and `request_timeout_seconds`
(defaults 180, 45, 30). For Codex, `codex.probe_timeout_seconds` controls each
installation/login probe (10 seconds), not the execution deadline.
`codex.summary_limit` bounds retained redacted output (12000 characters).
The official endpoint, sandbox modes, permitted status targets, single writer
and no-retry policy are intentional safety constraints, not user-tunable limits.

## Browser preferences and repository selection

The primary repository ID is local. Add optional aliases at the top level
of the same local YAML and restart the API:

```yaml
repositories:
  tools:
    path: ../../my-tools
    expected_branch: main
```

Database and credential directories must remain outside every target.
Browser preferences for model, reasoning, timeout, reader limit and ClickUp
filters/write switches are saved to SQLite. Saved fields override initial
environment and YAML values; explicit CLI timeout/model flags win. Changes apply
to new executions. Theme and sidebar preferences use local browser storage.
Protect the database like a private project file.
