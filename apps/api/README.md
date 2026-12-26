# SNX Harness API and CLI

Python 3.13 package `harness`. From this directory:

```sh
uv sync --dev
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run pyright
```

Configuration is relative to the invocation directory. From the monorepo root,
use `uv run --project apps/api snx init`, `uv run --project apps/api snx doctor`
and `uv run --project apps/api snx serve` to share CLI, API and web state.
The service binds 127.0.0.1:8765; see ../../docs/api.md. A disconnected provider
or invalid target intentionally fails doctor. Tests use disposable Git repositories.
