# 🌅 Huerise

[![CI](https://github.com/mathisarends/huerise/actions/workflows/ci.yml/badge.svg)](https://github.com/mathisarends/huerise/actions/workflows/ci.yml)
[![Python 3.14 and 3.15](https://img.shields.io/badge/python-3.14%20%7C%203.15-blue)](pyproject.toml)
[![MIT license](https://img.shields.io/badge/license-MIT-informational)](LICENSE)

**Turn your Philips Hue lights into a sunrise alarm.** Set an alarm for
**07:30** on your phone and choose a 30-minute fade. At **07:00** your
lamps turn on at 1% and gradually brighten to the levels in your Hue scene.

**Contents**<br>
[Demo](#try-the-demo) · [Alarms](#set-an-alarm) · [Setup](#set-up-huerise) · [Phone](#open-on-your-phone) · [Guides](#guides)

<picture>
  <source media="(max-width: 520px) and (prefers-color-scheme: light)" srcset="docs/screenshots/phone-light.png">
  <source media="(max-width: 520px)" srcset="docs/screenshots/phone-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="docs/screenshots/phones-light.png">
  <img src="docs/screenshots/phones-dark.png" alt="Huerise on a phone with a 07:30 weekday alarm, a 09:00 weekend alarm and a sunrise preview." width="100%">
</picture>

## Try the demo

No Hue Bridge required. With Node.js 24 and [uv](https://docs.astral.sh/uv/)
installed, run these commands from the repository root.

```sh
npm --prefix frontend ci
npm --prefix frontend run demo
```

Open [the demo](http://127.0.0.1:8417/) and enter `demo`. Tap **⋯** next to
the 07:30 alarm and choose **Lichtvorschau** to watch a 30-minute sunrise
in 12 seconds. Pause or drag the slider to see how bright the room gets.

The demo uses the real scheduler with simulated lamps and three example
alarms. Stopping it discards your changes.

## Set an alarm

1. Tap **Neuer Wecker**. Choose the hour, then the minute on the
   [clock face](docs/screenshots/mobile-clock.png). Tap **Übernehmen**.
2. Open **Zeitplan** and pick weekdays or a single date.
3. Under [**Licht**](docs/screenshots/mobile-lighting.png), choose a scene
   and set the fade duration. Tap **Speichern** to save.

In the [alarm list](docs/screenshots/mobile-alarms.png), tap a time to
change it, a thumbnail to adjust the light or a name to edit everything.
Tap **Überspringen** to skip one morning. During a sunrise, open **Wecker**
to snooze or stop the lights.

## Set up Huerise

Your local server runs the alarm even when your phone is off. Use a
computer that stays awake on the same network as your Hue Bridge and
choose a Hue scene that turns on at least one lamp.

### 1. Start the server

You need [Docker](https://docs.docker.com/engine/install/) with Compose. The
images run on 64-bit Intel, AMD and ARM, including a Raspberry Pi with a
64-bit OS. Download the Compose file and pair your bridge. Press its link
button when asked.

```sh
mkdir huerise && cd huerise
curl -fLO https://github.com/mathisarends/huerise/releases/latest/download/compose.yml
docker run --rm --pull always ghcr.io/mathisarends/huerise setup > .env
docker compose up -d
```

Open [Huerise](http://127.0.0.1:8080/). `setup` writes a random
`HUERISE_API_KEY` and both Hue credentials to `.env`. Keep that file on the
server and run one server per bridge. If setup finds no bridge or several,
append `--bridge` and the IP address to `setup`.

To update, run `docker compose pull`, then `docker compose up -d`. Alarms and
run history stay in the `alarms` volume.

<details>
<summary>Windows PowerShell</summary>

Use `curl.exe` instead of `curl` and write `.env` as ASCII.

```powershell
docker run --rm --pull always ghcr.io/mathisarends/huerise setup | Out-File -Encoding ascii .env
```

</details>

<details>
<summary>Run from source with Python and Node.js 24</summary>

Install [uv](https://docs.astral.sh/uv/), clone the repository and start the
server. Leave it running.

```sh
git clone https://github.com/mathisarends/huerise.git
cd huerise
uv run --locked huerise setup > .env
uv run --locked huerise serve
```

In a second terminal at the repository root, start the web app and open
[Huerise](http://localhost:5173/).

```sh
npm --prefix frontend ci
npm --prefix frontend run dev
```

</details>

### 2. Open the web app

Sign in with the `HUERISE_API_KEY` from `.env` and
[set an alarm](#set-an-alarm).

To test real lamps, open **Lichtszenen** and tap the sunrise icon on a
scene. **Licht starten** turns on the lights immediately. You can stop
the test under **Wecker**.

Check [server readiness](http://127.0.0.1:8000/ready) before relying on
an alarm. A missing bridge returns HTTP 503. Keep a backup alarm for
important mornings in case the server, bridge or lights lose power.

## Open on your phone

The local addresses above work only on the server. On a home network you
trust, add `HUERISE_WEB_BIND=0.0.0.0` to `.env`, run `docker compose up -d`
again and open `http://<server-ip>:8080` on your phone. This sends your key
unencrypted. For HTTPS or access from outside, use a
[private HTTPS proxy](docs/configuration.md#network-access).

Sign in with `HUERISE_API_KEY`. Over HTTPS on supported phones, choose
**Add to Home Screen** to launch Huerise in its own window.

## Guides

- [Web app controls](frontend/README.md#using-the-app) · [Desktop screenshots](frontend/README.md#desktop)
- [Light profiles](docs/configuration.md#profiles) · [Scheduling and recovery](docs/configuration.md#scheduling-and-interruptions)
- [HTTP examples](docs/clients.md#http) · [MCP setup and tools](docs/clients.md#mcp)
- [Development](docs/development.md) · [MIT license](LICENSE)
