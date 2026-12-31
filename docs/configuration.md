# Configuration

The server reads environment variables and a local `.env` file. Environment
variables take precedence. Restart the server to change these settings.

| Setting | Purpose |
| --- | --- |
| `HUERISE_API_KEY` | Required shared bearer token for HTTP and MCP. Use a random printable ASCII string without spaces. |
| `HUE_BRIDGE_IP` | Bridge IPv4 address, used on the server only. |
| `HUE_APP_KEY` | Hue application key, used on the server only. |
| `HUERISE_CONFIG` | Optional path to the server's YAML profile file. |
| `HUERISE_DATABASE` | SQLite path, default `huerise.sqlite3` in the working directory. The example uses `data/huerise.sqlite3`. |
| `HUERISE_POLL_SECONDS` | Delay between checks when no alarm is due, from `0.1` to `1` second. Defaults to `1`. |
| `HUERISE_PORT` | API host port for Docker Compose, default `8000`. |
| `HUERISE_VERSION` | Image version for Docker Compose, default `latest`. Set `0.4` or `0.4.0` to pin it. |
| `HUERISE_WEB_BIND` | Host address for the web app in Docker Compose, default `127.0.0.1`. |
| `HUERISE_WEB_PORT` | Web app host port for Docker Compose, default `8080`. |
| `HUERISE_API_ORIGIN` | Optional Vite proxy target in the development server's environment, default `http://127.0.0.1:8000`. |

`huerise setup` pairs a bridge and prints `HUERISE_API_KEY`, `HUE_BRIDGE_IP`
and `HUE_APP_KEY` for `.env`. Every run creates new keys.

The server can start without Hue credentials so you can set up alarms.
Scene discovery and sunrise execution require a reachable, paired bridge.
Check the connection with `GET /api/v1/scenes` before relying on an alarm.
A saved alarm alone does not confirm that its scene exists.

## Network access

`huerise serve` listens on `127.0.0.1:8000`. Use `--host` and `--port` to
choose a different address. Docker Compose publishes the same loopback address.
For a client on another device, use a private network with an HTTPS reverse
proxy or an authenticated tunnel. Forward the Authorization header and allow
streaming on `/api/v1/mcp/`. Use the server's reachable address in the client.

By default the server waits for open connections on shutdown. To limit
that wait, use `huerise serve --timeout-graceful-shutdown 30` (in seconds).

Compose serves the web app on `127.0.0.1:8080`. Route the entire origin
through your private HTTPS proxy to use it on a phone. With
`HUERISE_WEB_BIND=0.0.0.0` it is reachable from your network over plain HTTP,
so anyone who can read that traffic can read the API key. The web container
forwards requests under `/api/` to `huerise:8000` on the Compose network.
To host the app without Compose, serve `frontend/dist/` at the origin root and
forward `/api/` with the Authorization header, as [Nginx](../frontend/nginx.conf)
does in the web container.
Only the Python service receives the server and bridge credentials from
Compose. The browser sends the key you enter when connecting.

The API key grants control of every scene and alarm on this server. Keep
it out of source control, URLs, screenshots and shared client configuration.
The health probe and API documentation are public. Every
operation that reads or changes profiles, scenes or alarms requires the key.
Huerise uses Hueify's default local bridge connection settings. Keep the
bridge and server on a trusted network.

## Profiles

Without `HUERISE_CONFIG`, the server looks for `huerise/profiles.yml` under
the user's configuration directory. On Linux this is normally `~/.config`,
on macOS `~/Library/Application Support`, and on Windows `%APPDATA%`.
The example environment and Docker Compose use `config/profiles.yml` next to
`compose.yml`. Compose mounts the directory at `/config`.

```yaml
profiles:
  default:
    scene: Bedroom/Energize
    duration: 30m
  weekend:
    scene: Bedroom/Relax
    duration: 45m
```

- A scene can be a UUID, a unique name, or `Room/Name` or `Zone/Name`.
  A UUID avoids ambiguity between groups with the same name.
- Use letters, digits, hyphens and underscores for profile names. A lone
  profile is the default. With several profiles, name one `default` or
  select a profile explicitly.
- Durations must resolve to whole seconds from 1 to 6000. Examples include
  `90s`, `30m`, `1h15m` and `100m`. The bridge rejects longer transitions.
- You can also pass a scene directly. Its default fade lasts 30 minutes.
  Setting both a scene and a profile is an error.
- Alarms store a snapshot of the scene reference and duration. To apply a
  changed profile to an existing alarm, select that profile again. Changing
  only the wake time keeps the snapshot. Editing the actual Hue scene on the
  bridge changes the colours and brightness the next recall uses.

## Scheduling and interruptions

The wake time is the target for the scene's saved brightness. Huerise
subtracts the duration in UTC. The start can fall on the previous day.
Weekdays refer to the local wake date. Use IANA names such as `Europe/Berlin`.
A missing local time in spring moves forward by the DST gap. A repeated
time in autumn runs only on its first occurrence.

Run one server process per bridge, keep its clock synchronised and disable
system sleep. By default the scheduler checks SQLite about once a second.
Allow for polling, command spacing and network latency.

### What gets stored

The schedule and the current run have separate IDs. Each run keeps its
original scene reference, duration and wake time. Once Huerise resolves
the scene it records the scene UUID and the lights the scene turns on.
Use a scene with explicit on actions for the lights you want to wake up to.

- Saving the next occurrence and recording the current run use a single
  SQLite transaction. A restart can pick up pending work.
- Skipping, pausing or deleting a schedule leaves an existing run alone.
  Its history survives deletion. Use the run's ID to [cancel or snooze](clients.md#control-one-sunrise).
- The server adds the `alarm_runs` table on upgrade. History starts with
  the new version. Existing schedules are preserved. Back up the SQLite
  file with the service stopped before upgrading. Keep the Docker volume
  when recreating the container.

### If the server or bridge fails

| Situation | What Huerise does |
| --- | --- |
| The server starts partway through a sunrise window | Shortens the fade to the remaining time. A new start after wake time is recorded as `missed`. |
| A scene lookup fails temporarily or no connection could be made | Tries again with increasing delays, up to 30 seconds. A pending start gets another chance about three seconds before wake time if it would otherwise wait longer. An invalid scene or rejected key fails the run. |
| A write may have arrived before the connection failed | Reads the target lights before taking further action. It never blindly repeats the 1% command. |
| The bridge is already fading the lights | Leaves the transition to Hue. The server can restart without restarting the transition. |
| The bridge reports the lights still at the starting level | Can send the remaining transition without resetting the brightness. A late transition is limited to five seconds after wake time. |
| A lamp is unreachable or the target brightness cannot be confirmed | Checks again for up to ten seconds after wake time for a running fade, then records a failure. |

The schedule's `lastResult` describes dispatch. For example, `started` means
the transition was handed to Hue. Inspect `GET /api/v1/alarm-runs` for the
result of the individual run. `completed` requires a check of the reported
power and brightness of the target lamps. It cannot confirm physical light
output or that anyone woke up.

### If someone changes the lights

Huerise listens to Hue light events and checks running fades about every
15 seconds. Off events and drops in brightness prompt an earlier check.
An observed switch-off, a clear drop from a previous reading or brightness
above the target marks the run `interrupted`. A newer Huerise sunrise on
overlapping lamps also supersedes the older run.

Huerise leaves the lights alone after an interruption. This does not stop
other lamps that are already fading on the bridge. Hue cannot always tell
Huerise who changed a lamp. A colour change, a brightness increase within
the planned range or a brief toggle between checks can go undetected.
For an explicit stop use the cancel operation. The `hold` mode depends on
how the bridge reports brightness during a transition.

### Monitoring

- `GET /health` checks that the web process responds. Docker uses this
  for liveness, so a temporary bridge outage does not make the server
  appear dead.
- `GET /ready` returns 200 when a scheduler poll has succeeded in the
  last 15 seconds, a SQLite write probe succeeds and the Hue Bridge
  responds. Otherwise it returns 503. It sends no lighting commands.
- `GET /api/v1/status` and `huerise_get_status` require authentication.
  They show the component checks, the last scheduler poll, the last
  successful bridge probe, the next scheduled start and the most recent
  failed or missed run. A ready server does not guarantee every scene
  still exists or every lamp is powered.
- `huerise serve` writes JSON logs to stderr. Successful `/health` and
  `/ready` probes are left out, failed ones are logged. Filter HTTP requests
  by the logger `fastapi_canon.access` and MCP calls and alarm jobs by
  `fastapi_canon.operations`.

## Migration from v0.3

1. Keep your profiles file. Point `HUERISE_CONFIG` on the server at its existing
   location if you use the example environment. Convert fractional-second
   durations to whole seconds.
2. Pair the bridge with `huerise setup`, or set the bridge IP and Hue app key.
   The server no longer calls `huego`. Remove `HUERISE_HUEGO` and configure
   a separate `HUERISE_API_KEY` for Huerise clients.
3. Start the server and use `GET /api/v1/profiles` to check the file.
   The old `--config` option becomes the server's `HUERISE_CONFIG` setting.
4. Update your cron job to call `POST /api/v1/sunrises` or replace it with a
   stored alarm. Remove duplicate triggers. A cron start at 07:00 with a
   30-minute fade corresponds to a Huerise wake time of 07:30.

The last standalone Go CLI remains available at tag `v0.3.0`.
