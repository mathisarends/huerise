# Huerise web app

The responsive German interface runs in a browser. It uses React,
TypeScript, Vite, TanStack Query and the [Canon SDK](api/). Python owns
the database, schedules, sunrise runs and Hue connection. The browser
can close while the server keeps running.

<p align="center">
  <a href="../docs/screenshots/mobile-alarms.png"><img src="../docs/screenshots/mobile-alarms.png" width="32%" alt="Mobile alarm list with weekday and weekend alarms enabled."></a>
  <a href="../docs/screenshots/mobile-clock.png"><img src="../docs/screenshots/mobile-clock.png" width="32%" alt="Touch dial with 07 selected on the outer ring of the 24-hour clock."></a>
  <a href="../docs/screenshots/mobile-lighting.png"><img src="../docs/screenshots/mobile-lighting.png" width="32%" alt="Light settings with the Lavendel scene selected and a 30-minute fade."></a>
</p>

## Run locally

From the repository root, install the workspace with Node.js 24 and
`npm --prefix frontend ci`. This also compiles `@huerise/api`.

| Goal | Command from the repository root | Open |
| --- | --- | --- |
| Simulated lamps and temporary alarms | `npm --prefix frontend run demo` with uv installed | [Demo](http://127.0.0.1:8417/) using `demo` |
| Edit the UI with live reload | `npm --prefix frontend run dev` alongside `uv run --locked huerise serve` | [Vite](http://localhost:5173/) using `HUERISE_API_KEY` |
| Both services in Docker | `docker compose -f compose.yml -f compose.build.yml up --build -d` after [configuring the server](../README.md#1-start-the-server) | [Web app](http://127.0.0.1:8080/) using `HUERISE_API_KEY` |

For another local API port, set `HUERISE_API_ORIGIN` in the environment
of the Vite process. The default is `http://127.0.0.1:8000`. Serve the
production files from `frontend/dist/` at the origin root and forward
`/api/` to Huerise with the Authorization header. The [Compose setup](../compose.yml)
does this with [Nginx](nginx.conf). For a phone on your network, see
[network access](../docs/configuration.md#network-access). On supported
phones, open the HTTPS site and use **Add to Home Screen** to launch
Huerise in its own window. The app needs a connection to the server to
show and change alarms.

## Using the app

- Tap the time for a quick edit. Choose the hour on the outer or inner
  ring, then the minute. Drag the hand or use the plus and minus controls
  for fine adjustments. A keyboard also works with arrows, Home, End,
  Enter and Escape.
- Tap an alarm name for all settings or the thumbnail for light settings.
  Expand **Zeitplan** to choose weekdays or a one-off date. New alarms
  use the browser's time zone. Existing alarms keep their time zone.
- **Licht** accepts bridge scenes, server profiles and manually entered
  scene references. Tap the duration value to enter minutes and seconds.
  If multiple rooms are available, configure a [default profile](../docs/configuration.md#profiles)
  to preselect a scene.
- **Lichtvorschau** compresses the fade into a few seconds. It uses
  illustrative colours and averages known target brightness values.
  Without light data the percentage shows playback progress. Playback and
  simulated snooze send no commands to the bridge.
- **Licht starten** confirms an immediate sunrise on real lamps. During
  an active fade, use **Wecker** to snooze, stop, hold or finish it.
  **Verlauf** shows server activity, including scheduled and skipped runs.
- **Überspringen** skips one occurrence. Reverse it before the wake time
  via the alarm menu. Deleting a schedule leaves its history and any
  active run intact. **Neu anlegen** opens a copy for review. Saving the
  copy creates a new alarm ID.

## Desktop

The same app puts navigation at the top and shows each alarm’s scene and
fade duration alongside its wake time.

<picture>
  <source media="(prefers-color-scheme: light)" srcset="../docs/screenshots/alarms-light.png">
  <img src="../docs/screenshots/alarms-dark.png" alt="Desktop alarm list with the next sunrise starting at 07:00 for a 07:30 wake time.">
</picture>

## Storage and builds

The browser stores theme, playback speed and snooze duration locally.
The optional **In diesem Tab angemeldet bleiben** setting keeps the
server key in `sessionStorage` across reloads. Turning it off keeps the
key in memory. **Verbindung trennen** clears the session. Never put
Hue credentials or a server key into the frontend build.

Run `npm --prefix frontend run build` to typecheck and bundle the app.
See [development](../docs/development.md#web-development) for client
generation and tests. The original [HTML prototype](../prototype/)
runs independently of this app.
