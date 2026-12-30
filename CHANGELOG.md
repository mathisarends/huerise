# Changelog

## 0.4.0 — 2026-12-30

Huerise is a server again, now with a web app for your phone. You can deploy it
from two ready-made images without cloning the repository.

- Set alarms in a responsive German web app with a touch clock, light and dark
  themes and a sunrise preview.
- Deploy with the attached `compose.yml` and pair your bridge with
  `huerise setup`, which prints the `.env` settings including a new API key.
  See the [setup guide](https://github.com/mathisarends/huerise/blob/v0.4.0/README.md#set-up-huerise).
- Schedule one-time and weekly sunrises with time zones, pause, skip and
  restart recovery. Alarms live in SQLite and the Hue Bridge runs the fade.
- Cancel or snooze one sunrise without changing its schedule. Immediate
  starts return a run ID too.
- Keep a durable history of wake runs. Reconcile uncertain commands with Hue,
  observe interruptions and expose scheduler, SQLite and bridge readiness.
- Control alarms over an HTTP API or fourteen authenticated MCP tools.
- `huerise serve` writes JSON logs to stderr and leaves out successful
  `/health` and `/ready` probes.

### Upgrading from 0.3

The standalone Go CLI is gone. The server requires `HUERISE_API_KEY` and stores
alarms itself. Follow the
[migration guide](https://github.com/mathisarends/huerise/blob/v0.4.0/docs/configuration.md#migration-from-v03)
before replacing the CLI or a cron job. The CLI remains available at tag `v0.3.0`.

## 0.3.0 — 2026-12-02

Huerise is now a small CLI on top of huego v0.3 instead of a FastAPI server.

- `huerise start [profile] [--duration]` recalls the scene at 1%, then recalls
  it again with the full duration as transition, so the bridge runs the fade.
  Nothing keeps running afterwards; any other command to those lights ends it.
- Profiles live in `<config dir>/huerise/profiles.yml`. A scene is a huego
  target (name or UUID) and the duration a Go duration such as `30m`.
- Removed: the HTTP API, API keys, Docker image, run history and request IDs,
  `doctor`, bridge onboarding (use `huego setup`), the stepped fade with its
  event-stream override watcher, and the delayed after-alarm scene.

## 0.2.0 — 2026-10-25

- Adopt Canon 0.7 feature composition, managed Dishka lifetimes, and declarative
  HTTP error and success contracts.
- Separate shared platform infrastructure, Hue domain ports, application
  workflows, concrete adapters, and explicit API response mappings.
- Replace handwritten exception routers with RFC 9457 Problem Details and
  stable error codes; regenerate the Go client from the same contracts.
- Add ty, four enforced architecture contracts, branch coverage, and shared Poe
  tasks used by local checks and Linux/Windows CI.
- Package the application distribution into the production container, reduce
  the build context, and fix the example environment and YAML setup.

### Migration from 0.1.x

Upgrade the server and CLI together. Routes, successful payloads, API keys, and
the YAML format remain compatible. Error responses now use
`application/problem+json` with `type`, `title`, `status`, and stable `code`.
Configuration failures retain sanitized `issues`; request validation now uses
`errors` with JSON pointers.

CLI JSON failures preserve server error codes such as `authentication_required`
and `configuration_invalid`. Exit codes remain `1` for general failures, `2`
for invalid input/configuration, and `3` for authentication failures. HTTP 422
request validation also returns exit code `2`.

The ASGI entry point is now `huerise.app:app`. Docker and `python -m huerise.main`
already use it; update custom Uvicorn commands accordingly.
