# Configuration

The server reads environment variables and a local `.env` file. Environment
variables take precedence. Restart the server to change these settings.

| Setting | Purpose |
| --- | --- |
| `HUERISE_API_KEY` | Required shared bearer token for the web app, REST, MCP and CLI. Use a random printable ASCII string without spaces. |
| `HUE_BRIDGE_IP` | Bridge IPv4 address, used on the server only. |
| `HUE_APP_KEY` | Hue application key, used on the server only. |
| `HUERISE_CONFIG` | Optional path to the server's YAML profile file. |
| `HUERISE_DATABASE` | SQLite path, default `huerise.sqlite3` in the working directory. The example uses `data/huerise.sqlite3`. |
| `HUERISE_URL` | CLI base URL, default `http://127.0.0.1:8000`. |
| `HUERISE_PORT` | Host port for Docker Compose, default `8000`. Set the CLI URL to match. |

The server can start without Hue credentials so you can set up alarms.
Scene discovery and sunrise execution require a reachable, paired bridge.
Check the connection with `uv run huerise scenes` before relying on an alarm.
A saved alarm alone does not confirm that its scene exists.

## Network access

`huerise serve` listens on `127.0.0.1:8000`. Use `--host` and `--port` to
choose a different address. Docker Compose publishes the same loopback address.
For a client on another device, use a private network with an HTTPS reverse
proxy or an authenticated tunnel. Forward the Authorization header and allow
streaming on `/api/v1/mcp/`. Use the server's reachable address in the client.

The API key grants control of every scene and alarm on this server. Keep
it out of source control, URLs, screenshots and shared client configuration.
The web app shell, health probe and API documentation are public. Every
operation that reads or changes profiles, scenes or alarms requires the key.
Huerise uses Hueify's default local bridge connection settings. Keep the
bridge and server on a trusted network.

## Profiles

Without `HUERISE_CONFIG`, the server looks for `huerise/profiles.yml` under
the user's configuration directory. On Linux this is normally `~/.config`,
on macOS `~/Library/Application Support`, and on Windows `%APPDATA%`.
The example environment and Docker Compose use `config/profiles.yml` in the
checkout. Compose mounts the directory at `/config`.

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

The wake time is the target for full brightness. The server subtracts the fade
duration from that instant in UTC. The start can fall on the previous day.
Weekdays refer to the local wake date. Use IANA zone names such as
`Europe/Berlin`. During the spring clock change, a missing time moves forward
by the size of the gap. A repeated time in autumn runs only on its first occurrence.

Run one server process per bridge and keep its clock synchronised. The scheduler
checks for due alarms about once a second. If it starts during a fade window,
it uses the remaining duration. A passed wake time is recorded as `missed`.
Skipping a one-time alarm makes it inactive. A weekly alarm moves on to
the next selected day. Disabling, skipping or deleting an alarm leaves a
sunrise already handed to the bridge alone.

The scheduler commits a claim in SQLite before sending light commands.
A restart cannot replay that claim. A crash between the claim and the bridge
acknowledgement can leave the outcome at `claimed`. A bridge error records
`failed`. Check the lights before starting again. The server does not retry
an uncertain write, which could reset the scene to 1%.

Huerise recalls the scene at 1%, waits one second for the bridge to settle,
then recalls the saved scene with a transition. Allow for polling, this delay
and network latency. Once the second call succeeds, the bridge runs the fade
independently. `started` confirms handoff. A switch, the Hue app or another
scene command can interrupt the fade. Unreachable lights can miss it.

## Migration from v0.3

1. Keep your profiles file. Point `HUERISE_CONFIG` on the server at its existing
   location if you use the example environment. Convert fractional-second
   durations to whole seconds.
2. Configure Hueify with the bridge IP and Hue app key or pair it once.
   The server no longer calls `huego`. Remove `HUERISE_HUEGO` and configure
   a separate `HUERISE_API_KEY` for Huerise clients.
3. Start the server and use `uv run huerise profiles --json` to check the file.
   The old `--config` option becomes the server's `HUERISE_CONFIG` setting.
4. Either keep your cron job calling the new HTTP CLI or replace it with a
   stored alarm. Remove duplicate triggers. A cron start at 07:00 with a
   30-minute fade corresponds to a Huerise wake time of 07:30.

The last standalone Go CLI remains available at tag `v0.3.0`.
