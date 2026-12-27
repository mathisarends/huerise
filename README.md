# 🌅 Huerise

[![CI](https://github.com/mathisarends/huerise/actions/workflows/ci.yml/badge.svg)](https://github.com/mathisarends/huerise/actions/workflows/ci.yml)
[![Python 3.14 and 3.15](https://img.shields.io/badge/python-3.14%20%7C%203.15-blue)](pyproject.toml)
[![MIT license](https://img.shields.io/badge/license-MIT-informational)](LICENSE)

**Turn your Philips Hue lights into a sunrise alarm.** Set your wake time
to **07:30** and choose a 30-minute fade. At **07:00**, Huerise turns your
bedroom lights on at 1%. Your Hue Bridge gradually brightens each lamp to
the level you saved in your scene.

[Try the demo](#try-the-web-app-with-simulated-lights) · [Mobile screenshots](#2-open-the-web-app) · [Watch the sunrise (9 seconds)](docs/sunrise.mp4)

<picture>
  <source media="(prefers-color-scheme: light)" srcset="docs/screenshots/alarms-light.png">
  <img src="docs/screenshots/alarms-dark.png" alt="Huerise shows the next alarm at 07:30, the light start at 07:00 and three saved schedules.">
</picture>

Set a weekday alarm in the [web app](#2-open-the-web-app), over
[HTTP](docs/clients.md#http) or through an [MCP client](#connect-an-mcp-client).
Huerise runs as a local Python server and saves alarms in SQLite, so you
can close the client. Skip tomorrow’s sunrise or snooze for five minutes
without changing your schedule.

## Try the web app with simulated lights

From a checkout, use Node.js 24 and [uv](https://docs.astral.sh/uv/).

```sh
npm --prefix frontend ci
npm --prefix frontend run demo
```

Open [the demo](http://127.0.0.1:8417/) and enter `demo`. It runs the
real API and scheduler against simulated lamps and a temporary SQLite
database with three example alarms. Stopping the demo discards its changes.
No Hue Bridge or server key is needed.

Choose **Lichtvorschau** to watch the fade in seconds. You can pause
the preview or drag the slider to see the room at any point in the sunrise.

[![Two bedside lamps brighten from 1% at 07:00 to 85% at 07:30 while it’s still dark outside.](docs/sunrise.webp)](docs/sunrise.mp4 "Watch the 9-second demo")

## Quickstart

You can **try scheduling without a Hue Bridge**. To run a sunrise, you’ll
need a bridge, a scene that turns at least one lamp on, and a computer
that stays awake on the same network.

### 1. Start the server

Use [uv](https://docs.astral.sh/uv/) with Python 3.14 or 3.15. Clone the
repository and generate a key for your HTTP and MCP clients.

```sh
git clone https://github.com/mathisarends/huerise.git
cd huerise
uv run --locked python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Copy [.env.example](.env.example) to `.env` and set `HUERISE_API_KEY` to
the printed value. If you have a bridge, add `HUE_BRIDGE_IP` and
`HUE_APP_KEY` to the same file. Keep those two values on the server.

<details>
<summary>How to pair your Hue Bridge</summary>

Press the link button on the bridge when prompted, then copy the printed
`HUE_BRIDGE_IP` and `HUE_APP_KEY` into `.env`.

```sh
uv run python -c "from hueify.onboarding import setup; setup()"
```

</details>

Start Huerise and leave it running.

```sh
uv run --locked huerise serve
```

For Docker, use `docker compose up --build -d` with the same `.env`.
Compose stores alarms and run history in a separate `alarms` volume.
Run only one server per bridge.

### 2. Open the web app

With Docker Compose, open [Huerise](http://127.0.0.1:8080/). If you
started the Python server directly, run the following in a second terminal
from the repository root and open [the development app](http://localhost:5173/).

```sh
npm --prefix frontend ci
npm --prefix frontend run dev
```

Enter `HUERISE_API_KEY`. Choose **Neuer Wecker**, tap the hour and
minute, then choose **Übernehmen**. Set **Zeitplan** and **Licht** and
choose **Speichern**. Without a bridge, you can enter a scene by name.
Tap a saved time to change it directly, the name to edit all details or
the scene image to adjust the light.

<p align="center">
  <a href="docs/screenshots/mobile-alarms.png"><img src="docs/screenshots/mobile-alarms.png" width="32%" alt="Mobile alarm list with weekday and weekend alarms enabled."></a>
  <a href="docs/screenshots/mobile-clock.png"><img src="docs/screenshots/mobile-clock.png" width="32%" alt="Touch dial with 07 selected on the outer ring of the 24-hour clock."></a>
  <a href="docs/screenshots/mobile-lighting.png"><img src="docs/screenshots/mobile-lighting.png" width="32%" alt="Light settings with the Lavendel scene selected and a 30-minute fade."></a>
</p>

**Lichtvorschau** simulates the sunrise in your browser. To turn on real
lights, open **Lichtszenen**, select the sunrise icon on a scene and
confirm **Licht starten**. You can snooze or stop an active fade on the
**Wecker** tab. See [the web app guide](frontend/README.md) for details.

### 3. Set a weekday alarm over HTTP

Open the [interactive API](http://127.0.0.1:8000/docs), choose **Authorize**
and paste your `HUERISE_API_KEY`. With a bridge connected, use
`GET /api/v1/scenes` to find your own `Room/Scene` name.

In `POST /api/v1/alarms`, choose **Try it out**. Paste this example,
adjust the scene and time zone, then choose **Execute**.

```json
{
  "scene": "Bedroom/Dawn",
  "name": "Weekdays",
  "wakeTime": "07:30",
  "timezone": "Europe/Berlin",
  "durationSeconds": 1800,
  "weekdays": ["mon", "tue", "wed", "thu", "fri"]
}
```

`wakeTime` is local. The response shows `nextStartAt` and `nextWakeAt` in
UTC. In winter, that’s 06:00 and 06:30 UTC for the Berlin alarm above.
For a single morning, replace `weekdays` with `onDate` and a future date
in `YYYY-MM-DD` format.

### 4. Try a sunrise over HTTP

Saving an alarm doesn’t check the scene. To test it in one minute, send
the following to `POST /api/v1/sunrises` with your own scene name.
**This turns on the lights immediately.**

```json
{"scene": "Bedroom/Dawn", "durationSeconds": 60}
```

Use the returned `runId` to [stop or snooze this sunrise](docs/clients.md#control-one-sunrise).
Your weekday schedule stays intact.

## Connect an MCP client

Use Streamable HTTP at `http://127.0.0.1:8000/api/v1/mcp/` with the
trailing slash. Send `Authorization: Bearer <HUERISE_API_KEY>` on every
request. For clients that support this TOML format, set `HUERISE_API_KEY`
in the client’s environment.

```toml
[mcp_servers.huerise]
url = "http://127.0.0.1:8000/api/v1/mcp/"
bearer_token_env_var = "HUERISE_API_KEY"
```

> Skip my next weekday sunrise and tell me when the lights will come on again.

## Before you rely on it

Check [readiness](http://127.0.0.1:8000/ready) for the scheduler, database
and bridge connection. Without a bridge, expect HTTP 503. For details,
use `GET /api/v1/status`.

If the server starts partway through a sunrise, Huerise can shorten the
fade to keep your wake time. A power cut or an unreachable lamp can still
interrupt it. Keep a backup alarm for important mornings.

[Video (MP4)](docs/sunrise.mp4) · [HTTP and MCP tools](docs/clients.md) · [Profiles](docs/configuration.md#profiles) · [Scheduling and recovery](docs/configuration.md#scheduling-and-interruptions) · [Development](docs/development.md) · [MIT license](LICENSE)
