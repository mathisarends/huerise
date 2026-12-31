# 🌅 Huerise

[![CI](https://github.com/mathisarends/huerise/actions/workflows/ci.yml/badge.svg)](https://github.com/mathisarends/huerise/actions/workflows/ci.yml)
[![Python 3.14 and 3.15](https://img.shields.io/badge/python-3.14%20%7C%203.15-blue)](pyproject.toml)
[![MIT license](https://img.shields.io/badge/license-MIT-informational)](LICENSE)

**Turn your Philips Hue lights into a sunrise alarm.** Set an alarm for
**07:30** on your phone and choose a 30-minute fade. At **07:00** your
lamps turn on at 1% and gradually brighten to the levels in your Hue scene.

<picture>
  <source media="(max-width: 520px) and (prefers-color-scheme: light)" srcset="docs/screenshots/phone-light.png">
  <source media="(max-width: 520px)" srcset="docs/screenshots/phone-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="docs/screenshots/phones-light.png">
  <img src="docs/screenshots/phones-dark.png" alt="Huerise on a phone with a 07:30 weekday alarm, a 09:00 weekend alarm and a sunrise preview." width="100%">
</picture>

## Try the demo

With Node.js 24 and [uv](https://docs.astral.sh/uv/), run this from the
repository root. No Hue Bridge needed.

```sh
npm --prefix frontend ci
npm --prefix frontend run demo
```

Open [the demo](http://127.0.0.1:8417/) and enter `demo`. Tap **⋯** next to
the 07:30 alarm and choose **Lichtvorschau** to watch a 30-minute sunrise
in 12 seconds. Lamps are simulated and nothing is saved.

## Set an alarm

Tap **Neuer Wecker** and pick a [time](docs/screenshots/mobile-clock.png), days
under **Zeitplan** and a scene and fade under
[**Licht**](docs/screenshots/mobile-lighting.png). Tap **Speichern**. During a
sunrise, snooze or stop the lights under **Wecker**.
[All controls](frontend/README.md#using-the-app)

## Set up Huerise

Use a computer that stays awake on the same network as your Hue Bridge. Your
phone can be off.

### 1. Start the server

You need [Docker](https://docs.docker.com/engine/install/) with Compose on
64-bit Intel, AMD or ARM, including Raspberry Pi. Press the bridge's link
button when `setup` asks, or
[run from source](docs/development.md#run-from-source).

```sh
mkdir huerise && cd huerise
curl -fLO https://github.com/mathisarends/huerise/releases/latest/download/compose.yml
docker run --rm --pull always ghcr.io/mathisarends/huerise setup > .env
docker compose up -d
```

`setup` writes a random API key and both Hue credentials to `.env`. Keep that
file on the server and run one server per bridge. If setup finds no bridge or
several, append `--bridge <ip>`.

In PowerShell, use `curl.exe` and write `.env` as ASCII.

```powershell
docker run --rm --pull always ghcr.io/mathisarends/huerise setup | Out-File -Encoding ascii .env
```

Update without losing alarms or run history.

```sh
docker compose pull
docker compose up -d
```

### 2. Open the web app

Open [Huerise](http://127.0.0.1:8080/), sign in with the `HUERISE_API_KEY`
from `.env` and set an alarm with a scene that turns on at least one lamp.

To test real lamps, tap the sunrise icon on a scene under **Lichtszenen**.
**Licht starten** turns them on immediately.

Check [server readiness](http://127.0.0.1:8000/ready) before relying on an
alarm. Without a bridge it returns HTTP 503. Keep a backup alarm for important
mornings.

## Open on your phone

On a trusted home network, add `HUERISE_WEB_BIND=0.0.0.0` to `.env`, rerun
`docker compose up -d` and open `http://<server-ip>:8080`. This sends your key
unencrypted. Otherwise, and for **Add to Home Screen**, use a
[private HTTPS proxy](docs/configuration.md#network-access).

## Guides

- [Light profiles](docs/configuration.md#profiles)
- [Scheduling and recovery](docs/configuration.md#scheduling-and-interruptions)
- [HTTP](docs/clients.md#http) and [MCP](docs/clients.md#mcp)
- [Development](docs/development.md)
