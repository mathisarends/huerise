# Huerise

**Wake up to your own Philips Hue scene.** Choose a wake time and
how long the sunrise should take. Huerise starts the lights at 1% and lets
your bridge fade them to the brightness saved in the scene.

> Wake me at 07:30 on weekdays with Bedroom/Energize. Start the sunrise
> half an hour earlier and skip tomorrow.

The lights come on around **07:00** on scheduled mornings. At **07:30** they
should reach the scene's saved brightness. If you get up early, switch the
lights off or cancel just this morning's sunrise. Your weekday schedule stays
in place.

Huerise is a local Python server. Connect [an MCP client](#connect-an-mcp-client)
or use the [HTTP API](docs/clients.md#http).
The server stores schedules and individual runs in SQLite, so you can close
your client after setting the alarm. Keep the server running on a machine
that stays awake and can reach your Hue Bridge.

## Get started

You need a Hue Bridge, a saved scene that turns at least one light on, and
a computer on the same network. For a local install use Python 3.14 or 3.15
and [uv](https://docs.astral.sh/uv/).

### 1. Connect the bridge

From the repository root, copy [.env.example](.env.example) to `.env` if
you don't already have one. Install the locked dependencies.

```sh
uv sync --locked
```

If you need a Hue application key, run the pairing command and press the
button on the bridge when prompted.

```sh
uv run python -c "from hueify.onboarding import setup; setup()"
```

Add the printed `HUE_BRIDGE_IP` and `HUE_APP_KEY` to `.env`. Generate a
separate `HUERISE_API_KEY` with the following command and save it there too.
Only that last key belongs on clients.

```sh
uv run python -c "import secrets; print(secrets.token_urlsafe(32))"
```

### 2. Start one server

```sh
uv run huerise serve
```

For Docker, use `docker compose up --build -d` with the same `.env`. Compose
keeps alarms and run history in the `alarms` volume. Local and Docker installs
use separate databases by default. Choose one server per bridge.

### 3. Set your first alarm

Open [the interactive API](http://127.0.0.1:8000/docs), choose **Authorize**
and enter the Huerise API key. Use `GET /api/v1/scenes` to pick a scene,
then send this example to `POST /api/v1/alarms` with your own scene name.

```json
{
  "scene": "Bedroom/Energize",
  "timezone": "Europe/Berlin",
  "weekdays": ["mon", "tue", "wed", "thu", "fri"],
  "wakeTime": "07:30",
  "durationSeconds": 1800
}
```

Check `nextStartAt` and `nextWakeAt` in the response. Both are UTC timestamps.
For a single morning, replace `weekdays` with `onDate` in `YYYY-MM-DD` format.

## Connect an MCP client

Use Streamable HTTP at `http://127.0.0.1:8000/api/v1/mcp/` and send
`Authorization: Bearer <HUERISE_API_KEY>` with each request. Keep the final
slash. For a client that supports TOML and a bearer token environment
variable, export the key in the client's environment and add this entry.

```toml
[mcp_servers.huerise]
url = "http://127.0.0.1:8000/api/v1/mcp/"
bearer_token_env_var = "HUERISE_API_KEY"
```

Ask your agent to list the available scenes, set a weekday alarm or snooze
the current sunrise for five minutes. A running sunrise has its own ID.
Cancelling it leaves the next scheduled alarm intact.

## Before you rely on it

- Open [readiness](http://127.0.0.1:8000/ready) to check the scheduler,
  SQLite write access and the connection to Hue. The authenticated
  `GET /api/v1/status` gives more detail.
- Test a short sunrise while you're awake. Send
  `{"scene":"Bedroom/Energize","durationSeconds":60}` to
  `POST /api/v1/sunrises`. This turns on the lights. Use the returned
  `runId` to [stop it early](docs/clients.md#control-one-sunrise).
- A server restart during the fade window can still leave time for a shorter
  sunrise. A switch, another automation, a power cut or an unreachable lamp
  can interrupt it. Keep an independent alarm for important mornings.

[HTTP and MCP examples](docs/clients.md) · [Configuration and recovery](docs/configuration.md) · [Development](docs/development.md) · [MIT licence](LICENSE)
