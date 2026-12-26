# Local API
Use Python 3.13, uv, typed async adapters and Pydantic boundaries. Domain never
imports transport. Compose ports at bootstrap. Translate failures without exposing
payloads. Keep SQLite migrations versioned and transactions short. Test HTTP,
WebSockets, cancellation and lock behavior with disposable fixtures. Check official
provider schemas before changing adapters. Run uv run pytest, ruff and pyright here.
