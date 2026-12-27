# Development

Use uv and Python 3.14 or 3.15. Install the locked environment and set a
throwaway `HUERISE_API_KEY` for Canon commands that import the server.
Point `HUERISE_DATABASE` at a scratch database in an existing directory.

```sh
uv sync --locked
uv run --locked ruff format --check
uv run --locked ruff check
uv run --locked smelt check
uv run --locked ty check
uv run --locked pytest --cov=src/huerise --cov-report=term-missing:skip-covered
uv run --locked fastapi-canon check composition
uv run --locked fastapi-canon check errors
uv run --locked fastapi-canon db upgrade head
uv run --locked fastapi-canon db check
uv build --no-sources
```

Tests inject a fake bridge or pass a mock HTTP transport to Hueify. The MCP test
uses the FastMCP client through the ASGI transport. The restart test applies
real migrations, starts the Canon job and opens the same SQLite file in
three fresh application instances.

## Application layout

- The [app factory](../src/huerise/app.py) registers the public `/health`
  probe. [Composition](../src/huerise/composition.py) installs Canon
  features, logging, SQLite and MCP under `/api/v1`.
- [Sunrise](../src/huerise/features/sunrise) owns the profile loader, scene
  lookup and Hueify adapter. One app-scoped client serializes pairs of
  scene recalls. The bridge handles the full fade.
- [Alarms](../src/huerise/features/alarms) owns schedules, the SQLAlchemy
  repository and its background consumer. A request-scoped use case checks
  the stored revision and advances the alarm. Canon's `Scoped` commits this
  change before calling Hueify. The outcome is stored in a separate transaction.
- Each feature registers providers and routers in `feature.py`. The presentation
  layer maps domain exceptions to Canon errors. HTTP handlers double as MCP
  tools and share the same authentication gate. MCP also verifies the token
  at the transport boundary.
- Each router binds `mcp = router.mcp` and registers tools with `@mcp.tool`.
  The running server exposes its HTTP contract at `/openapi.json`.
- Import domain and application types from the package outside that package.
  Keep the exports in `__init__.py` and `__all__` together. [Smelt](../smelt.yml)
  checks for imports spread across submodules and missing exports.

For a schema change, upgrade a scratch database first, edit the model, then run
`uv run fastapi-canon db revision --autogenerate -m "describe the change"`.
Review the new revision, upgrade again and check for drift.
`huerise serve` runs migrations before Uvicorn starts. For a direct
`uvicorn huerise.main:app` deployment, run the upgrade separately.

## Release

Update the project version, lock file and changelog before
tagging. CI runs on Linux and Windows. A matching `vMAJOR.MINOR.PATCH` tag
runs CI again, builds a wheel and source distribution, publishes a GHCR image
for Linux AMD64 and ARM64 and attaches the Python packages and checksums to
a GitHub release.
