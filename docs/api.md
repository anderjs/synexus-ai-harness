# Loopback API

The authenticated OpenAPI schema is at /openapi.json. Prefix routes with /api/v1.

| Method | Routes |
| --- | --- |
| GET | /health, /dashboard, /tasks, /tasks/{id} |
| POST | /tasks/{id}/plan, /tasks/{id}/dry-run, /tasks/{id}/run |
| GET | /executions, /executions/{uuid}, /executions/{uuid}/events, /executions/{uuid}/changes |
| POST | /executions/{uuid}/cancel |
| GET | /repositories, /repositories/{id}/status, /settings |
| PATCH | /settings (validated editable settings object) |
| GET | /integrations/clickup/status, /integrations/codex/status |
| POST | /integrations/clickup/connect, /integrations/clickup/test |
| WS | /ws/executions/{uuid}?after=0 |

Plan/run require a unique UUID Idempotency-Key header. A retry of the same
request returns its execution ID. HTTP 202 follows admission and journal creation,
not agent completion. Optional repository_id selects an allowlisted alias, never a path.
GET task and execution lists accept limit (1–200) and offset. Errors include a safe
error message; X-Request-ID is assigned per request. No cross-origin CORS grants.

The local process generates a random session credential at ~/.harness/session
(mode 0600). Vite injects X-SNX-Session server-side on same-origin requests
with X-SNX-Client: web. WebSockets require the exact web origin. Do not share
the session file or add credentials to client code. A trusted local CLI can read
the schema without placing the credential on the command line:

```sh
printf 'X-SNX-Session: %s\n' "$(cat ~/.harness/session)" | curl -fsS -H @- http://127.0.0.1:8765/openapi.json
```

Events use monotonically increasing per-execution sequence numbers. Reconnect
with the last observed sequence. SQLite and the browser each retain at most 500
events per execution. Older events may have expired. Browser disconnects do not
own or cancel jobs. Cancel records a request; the owning process stops its own
agent process group. Never signal a PID supplied by a browser.
