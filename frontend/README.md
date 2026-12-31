# Huerise web app

The responsive German interface uses React, TypeScript, Vite, TanStack Query
and the [Canon SDK](api/). Alarms run on the Python server, so you can close
the browser.

<p align="center">
  <a href="../docs/screenshots/mobile-alarms.png"><img src="../docs/screenshots/mobile-alarms.png" width="32%" alt="Mobile alarm list with weekday and weekend alarms enabled."></a>
  <a href="../docs/screenshots/mobile-clock.png"><img src="../docs/screenshots/mobile-clock.png" width="32%" alt="Touch dial with 07 selected on the outer ring of the 24-hour clock."></a>
  <a href="../docs/screenshots/mobile-lighting.png"><img src="../docs/screenshots/mobile-lighting.png" width="32%" alt="Light settings with the Lavendel scene selected and a 30-minute fade."></a>
</p>

## Run locally

The [demo](../README.md#try-the-demo) needs no bridge. To edit the UI with live
reload, use Node.js 24 and uv in the repository root. Run the server and Vite in
two terminals, open [Vite](http://localhost:5173/) and sign in with
`HUERISE_API_KEY`.

```sh
npm --prefix frontend ci
uv run --locked huerise serve
npm --prefix frontend run dev
```

For another API address, set `HUERISE_API_ORIGIN` for the Vite process. See how to
[build the Docker images](../docs/development.md#release) or
[host the app and open it on a phone](../docs/configuration.md#network-access).

## Using the app

- Tap a time for a quick edit. Drag the hand, use plus and minus or press the
  arrows, Home, End, Enter and Escape.
- Tap an alarm name for all settings or the thumbnail for the light. New alarms
  use the browser's time zone. Existing alarms keep theirs.
- **Licht** accepts bridge scenes, server profiles and typed scene references.
  Tap the duration to enter minutes and seconds. With several rooms, a
  [default profile](../docs/configuration.md#profiles) preselects a scene.
- **Lichtvorschau** sends no commands to the bridge. Colours are illustrative
  and brightness averages the known targets. Without light data the percentage
  shows playback progress.
- **Licht starten** asks before it starts a sunrise on real lamps. During a fade,
  **Wecker** offers snooze, stop, hold and finish.
- **Verlauf** includes scheduled and skipped runs.
- **Überspringen** skips one occurrence. Undo it in the alarm menu before the
  wake time.
- Deleting a schedule keeps its history and any active run. **Neu anlegen**
  opens a copy that gets a new alarm ID when saved.

## Desktop

<picture>
  <source media="(prefers-color-scheme: light)" srcset="../docs/screenshots/alarms-light.png">
  <img src="../docs/screenshots/alarms-dark.png" alt="Desktop alarm list with the next sunrise starting at 07:00 for a 07:30 wake time.">
</picture>

## Stored data

The browser stores theme, playback speed and snooze duration. The server key
stays in memory unless **In diesem Tab angemeldet bleiben** keeps it in
`sessionStorage` across reloads. **Verbindung trennen** clears the session.
Never put Hue credentials or a server key into the frontend build.

See [development](../docs/development.md#web-development) for builds, client
generation and tests.
