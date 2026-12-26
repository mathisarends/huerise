# Huerise

Wake up to a Philips Hue scene. Set a wake time of **07:30** and a fade of
**30 minutes** and the lights start at 07:00. They come on at 1% in the
scene's colours, then your Hue Bridge fades each light to its saved brightness.
Use a switch or the Hue app to take over at any time.

Manage alarms in the browser, from the CLI, over HTTP or from an MCP client.
One Python service runs the schedule and keeps alarms in SQLite. Clients can
disconnect as soon as the server confirms the alarm.

## Start the server

Use Python 3.14 or 3.15 and uv. Pair once on the same network as the bridge
if you don't already have Hue credentials.

```sh
uv sync --locked
uv run python -c "from hueify.onboarding import setup; setup()"
uv run python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Press the bridge's link button when prompted. Copy [.env.example](.env.example)
to `.env` if you don't have one. Fill in `HUE_BRIDGE_IP` and `HUE_APP_KEY`
from pairing. Set `HUERISE_API_KEY` to the random value from the last command.
Only the server needs the Hue credentials.

```sh
uv run huerise serve
```

Open [Huerise](http://127.0.0.1:8000/) and enter the Huerise API key. Choose
**New alarm**, a scene and a local wake time. Choose **Once** for a date or
**Weekly** for selected days. The browser keeps the key in memory until you
disconnect or reload.

### Docker

With the same `.env`, run `docker compose up --build -d` from this checkout.
Compose binds to localhost, keeps SQLite in the `alarms` volume and mounts
`config/` read-only. The server applies migrations at startup. Run
`docker compose down` to stop it. Removing the volume also deletes the alarms.

## Connect an MCP client

Use **Streamable HTTP** at `http://127.0.0.1:8000/api/v1/mcp/`. Send
`Authorization: Bearer <HUERISE_API_KEY>` on every request. Keep the final slash.
For clients that can read the bearer token from an environment variable,
export the Huerise key in the client's environment.

```toml
[mcp_servers.huerise]
url = "http://127.0.0.1:8000/api/v1/mcp/"
bearer_token_env_var = "HUERISE_API_KEY"
```

Try asking your agent to list the bedroom scenes, then set a 30-minute
sunrise that finishes at 07:30 on weekdays in Europe/Berlin. It can skip
a single morning without changing the weekly schedule.

[Tool arguments and HTTP examples](docs/clients.md) · [Running on another host](docs/configuration.md#network-access)

## Use the CLI

In a second terminal, with the same `.env` and the server running:

```sh
uv run huerise scenes
uv run huerise start --scene "Bedroom/Energize" --duration 20m
uv run huerise create-alarm --time 07:30 --timezone Europe/Berlin --weekdays mon tue wed thu fri --scene "Bedroom/Energize" --duration 30m
uv run huerise alarms --json
```

Substitute a scene from your own bridge. For shortcuts like `huerise start weekend`,
copy [the profile example](config/profiles.example.yml) to `config/profiles.yml`
and adapt the scenes. The running server reads the file again for each selection.

[Configuration and migration from v0.3](docs/configuration.md) · [Development](docs/development.md) · [MIT licence](LICENSE)
