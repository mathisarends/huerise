# Development

Use uv and Python 3.14 or 3.15. Install the locked environment and point
`HUERISE_DATABASE` at a scratch database in an existing directory.

```sh
uv sync --locked
uv run --locked smelt style sync --check --active
uv run --locked ruff check --no-fix --no-fix-only
uv run --locked ruff format --check
uv run --locked smelt check
uv run --locked ty check
uv run --locked pytest --cov=huerise --cov-report=term-missing:skip-covered
uv run --locked fastapi-canon check
uv run --locked fastapi-canon generate --check
uv run --locked alembic upgrade head
uv run --locked alembic check
uv build --no-sources
```

Tests inject a fake bridge or pass a mock HTTP transport to Hueify. The MCP test
uses the FastMCP client through the ASGI transport. The restart test applies
real migrations, starts the Canon job and opens the same SQLite file in
three fresh application instances.

`.env.example` is generated from `huerise/env.py`, and a test compares the two.
After changing a setting, write it again. Canon never overwrites a file, so
delete the old one first.

```sh
rm .env.example
uv run --locked fastapi-canon settings export huerise.composition:create_application --output .env.example
```

## Run from source

Pair your bridge, then start the server and leave it running.

```sh
git clone https://github.com/mathisarends/huerise.git
cd huerise
uv run --locked huerise setup > .env
uv run --locked huerise serve
```

In a second terminal at the repository root, start the web app with Node.js 24
and open [Huerise](http://localhost:5173/). Sign in with the `HUERISE_API_KEY`
from `.env`.

```sh
npm --prefix frontend ci
npm --prefix frontend run dev
```

## Web development

The [frontend](../frontend/README.md) is a separate npm workspace. Node.js
24 can build it from the committed SDK without a running Python server.
Use `npm --prefix frontend ci` after cloning or changing the lock file.
This also compiles `@huerise/api`.

[Canon](../fastapi-canon.toml) imports `huerise.main:app` to generate
[OpenAPI](../contracts/openapi.json) and the [TypeScript client](../frontend/api).
After an API change, run the following from the repository root.

```sh
npm --prefix frontend run generate:api
uv run --locked fastapi-canon generate --check
npm --prefix frontend run lint
npm --prefix frontend test
npm --prefix frontend run build
```

Commit the contract and SDK together with their server changes. Keep
custom query hooks and UI state in `frontend/src`. The generation script
sets a throwaway key and compiles the new SDK. The check in CI fails on
drift even if the app still typechecks.

For browser tests, build first, then run these commands inside `frontend/`.

```sh
npx playwright install chromium --only-shell
npm run test:e2e
```

Playwright starts the production build on loopback port 5187, Vite in
development mode on port 5188 and a fresh
[test server](../tests/web_demo/__main__.py) on port 8418. The tests use the HTTP
client and exercise migrations, authentication, the scheduler and SQLite.
They replace the Hue bridge in the application and discard the temporary
database afterwards. For all three browser engines, install Firefox and
WebKit too and run `npm run test:e2e -- --browser=all`.

## Application layout

- [Application](../huerise/composition.py) installs the Canon features, the
  alarm jobs, logging, SQLite and MCP. Routers name their own `/api/v1` prefix,
  so [health](../huerise/features/health) can serve the public `/health` and
  `/ready` probes at the root.
- [Sunrise](../huerise/features/sunrise) owns the profile loader, scene
  lookup and Hueify adapter. One app-scoped client spaces scene recalls,
  observes the target lights and listens for Hue events. The bridge handles
  the fade.
- [Alarms](../huerise/features/alarms) owns schedules, the SQLAlchemy
  repositories, active runs and readiness. Canon's `Scoped[T]`
  opens a transaction per `open()` block. One block around `ClaimDue`
  commits the schedule change and new run together. `RunAccess` opens
  a short one around each step. No SQLite write transaction is kept
  open while waiting for the bridge. Run revisions reject stale updates.
- Each feature registers providers and routers in `feature.py`. The presentation
  layer maps domain exceptions to Canon errors. HTTP handlers double as MCP
  tools and share the same authentication gate. MCP also verifies the token
  at the transport boundary.
- Use `@router.mcp.tool` for a single tool. Routers with several tools bind
  `mcp = router.mcp` once and use `@mcp.tool`.
  The running server exposes its HTTP contract at `/openapi.json`.
- Import domain and application types from the package outside that package.
  From another feature, import only what its own `__init__.py` exports.
  Keep the exports in `__init__.py` and `__all__` together.
  `fastapi-canon check` guards the layers, imports between features, names and
  where each kind of declaration lives. [Smelt](../smelt.yml) checks the code
  style and import cycles. It also keeps Hueify inside the sunrise
  infrastructure and `huerise/pairing.py`. The shared House Style lives in
  `.smelt/style.yml`. Use `uv run smelt style sync` after updating the pinned
  CLI. Edit Ruff settings in `.smelt/ruff.toml`.

For a schema change, upgrade a scratch database first, edit the model, then run
`uv run alembic revision --autogenerate --rev-id 0004 -m "describe the change"`
with the next free number. Review the new revision, especially drops, which
Alembic writes without asking. Upgrade again and check for drift.
The [environment](../huerise/migrations/env.py) keeps each upgrade in one
SQLite transaction, so a failed migration leaves the database as it was.
`huerise serve` runs migrations, then hands over to `fastapi-canon serve`.
Use `uv run --locked huerise serve --reload` to restart the server and scheduler
on source changes. Migrations run once before the reloader starts. Restart
the command after adding a migration. If you start the app with Uvicorn
or `fastapi-canon serve` yourself, run the upgrade first. Neither checks
the schema at startup.

## Release

Update the project version and lock file and add a `## MAJOR.MINOR.PATCH — DATE`
section to the changelog before tagging. That section becomes the release
notes, so use absolute links in it. CI runs on Linux and Windows. A matching
`vMAJOR.MINOR.PATCH` tag runs CI again and publishes two GHCR images for Linux
AMD64 and ARM64. The server uses the version as its tag, the web app adds
`-web`. A separate GHCR package would start out private, so both share one.
The GitHub release gets `compose.yml`, the Python packages and checksums.

`compose.yml` runs the published images. To build both from the checkout, use:

```sh
docker compose -f compose.yml -f compose.build.yml up --build -d
```
