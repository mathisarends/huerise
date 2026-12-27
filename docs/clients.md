# HTTP and MCP API

Start Huerise with `uv run huerise serve` or Docker Compose. Clients use the same
server and SQLite database. Only the server talks to the Hue Bridge.

## MCP

Connect via Streamable HTTP at `http://127.0.0.1:8000/api/v1/mcp/`. Authenticate
every request with the Huerise bearer token. Discovery is protected as well.

| Tool | HTTP operation under `/api/v1` | MCP arguments |
| --- | --- | --- |
| `huerise_get_status` | `GET /status` | `{}` |
| `huerise_list_scenes` | `GET /scenes` | `{}` |
| `huerise_list_profiles` | `GET /profiles` | `{}` |
| `huerise_start` | `POST /sunrises` | `{"sunrise":{"profile":"weekend","durationSeconds":1200}}` |
| `huerise_list_alarms` | `GET /alarms` | `{}` |
| `huerise_create_alarm` | `POST /alarms` | `{"alarm":{"wakeTime":"07:30","timezone":"Europe/Berlin","weekdays":["mon","fri"],"scene":"Bedroom/Energize"}}` |
| `huerise_update_alarm` | `PATCH /alarms/{id}` | `{"alarm_id":"<uuid>","changes":{"wakeTime":"08:00"}}` |
| `huerise_skip_next` | `POST /alarms/{id}/skip-next` | `{"alarm_id":"<uuid>"}` |
| `huerise_undo_skip` | `POST /alarms/{id}/undo-skip` | `{"alarm_id":"<uuid>","expected_revision":1}` |
| `huerise_delete_alarm` | `DELETE /alarms/{id}` | `{"alarm_id":"<uuid>"}` |
| `huerise_list_runs` | `GET /alarm-runs` | `{"alarmId":"<uuid>","limit":20}` |
| `huerise_list_active_runs` | `GET /alarm-runs/active` | `{}` |
| `huerise_cancel_run` | `POST /alarm-runs/{id}/cancel` | `{"run_id":"<uuid>","options":{"mode":"off"}}` |
| `huerise_snooze` | `POST /alarm-runs/{id}/snooze` | `{"run_id":"<uuid>","options":{"minutes":5}}` |

## Schedules

Use `{"sunrise":{}}` for the default profile. For a one-time alarm, replace
`weekdays` with `"onDate":"2030-07-14"` using a future local date.
Weekdays are `mon`, `tue`, `wed`, `thu`, `fri`, `sat`, `sun`.
Setting a date replaces the weekly schedule and setting weekdays replaces
the date. Changing the scene keeps the current duration. Selecting a profile
applies its scene and duration. You can override either duration with
`durationSeconds` in the same request. Set `enabled` to pause or resume.
A completed one-time alarm needs a future date to resume.

The optional `name` is trimmed and limited to 64 characters. Omit it or
send `null` on update to keep the current name. Send `""` to clear it.
Each run keeps an `alarmName` snapshot, including after a rename or deletion.

Alarm responses include a `revision`. Pass it as the optional HTTP query
parameter `expectedRevision` or the MCP argument `expected_revision` on
update, delete, skip or undo. A stale revision returns HTTP 409 with
`alarm_changed`. Fetch the latest schedule before trying again.

`skippedWakeAt` identifies the last skipped occurrence if it still matches
the schedule. Undo is available until that wake time passes. It restores
the occurrence and marks the corresponding history entry `restored`.
HTTP 409 with `no_skipped_occurrence` means there is no restorable skip.

## Scene previews

Each item from `GET /api/v1/scenes` includes `lights` for the lamps the
scene explicitly turns on. Entries carry the saved `brightness`, `colorX`,
`colorY` and `mirek` values when available. These are the target
settings saved on the bridge. An empty list means the scene turns on no
lamps. Reading scenes does not recall them.

## Control one sunrise

An alarm ID identifies a schedule. A run ID identifies a single sunrise.
Use `GET /api/v1/alarm-runs/active` to find the current run's `id`. An
immediate start also returns `runId` and `endsAt` in its response. If the
lights are switched off or turned up between the two start commands, the
server returns HTTP 409 with `sunrise_interrupted` and skips the fade.
History includes immediate starts, scheduled runs, snoozes and skipped
occurrences. Use `?alarmId=<uuid>` to filter by schedule. The default limit
is 50, with a maximum of 200.

| Action | Effect |
| --- | --- |
| Cancel with `off` | Turn off the lights the scene was set to switch on. This is the default. |
| Cancel with `hold` | Reapply the reported brightness of each lit, dimmable target with no transition. |
| Cancel with `finish` | Recall the scene immediately at its saved settings. |
| Snooze | Turn the targets off and create a separate run that finishes in 1 to 60 whole minutes. Its fade lasts up to 30 seconds. |
| Skip next | Skip the next **scheduled** wake time. During a sunrise this can be tomorrow. |

A pending snooze can be cancelled without sending another light command.
Cancelling or snoozing an expired or finished run returns HTTP 409.
After a `stop_unconfirmed` error, Huerise has cancelled further work on that
run. Check the lights manually. No follow-up snooze was scheduled.

## Test MCP discovery

Export the key in your environment to test discovery and list alarms from Python.

```python
import asyncio
import os

from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport


async def main():
    key = os.environ["HUERISE_API_KEY"]
    transport = StreamableHttpTransport(
        "http://127.0.0.1:8000/api/v1/mcp/",
        headers={"Authorization": f"Bearer {key}"},
    )
    async with Client(transport) as client:
        print([tool.name for tool in await client.list_tools()])
        result = await client.call_tool("huerise_list_alarms", {})
        print(result.structured_content)


asyncio.run(main())
```

## HTTP

[Interactive API](http://127.0.0.1:8000/docs) · [OpenAPI document](http://127.0.0.1:8000/openapi.json)

Send the inner `alarm`, `changes`, `options` or `sunrise` object as the JSON body.
HTTP clients get the alarm ID from the 201 response. Use that ID in the path.

```sh
curl -fsS http://127.0.0.1:8000/api/v1/alarms \
  -H "Authorization: Bearer $HUERISE_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"scene":"Bedroom/Energize","durationSeconds":1800,"wakeTime":"07:30","timezone":"Europe/Berlin","weekdays":["mon","tue","wed","thu","fri"]}'
```

To stop the current sunrise, set `RUN_ID` to its `id` from the active list.
The second request turns off the target lights if the run has started.

```sh
curl -fsS http://127.0.0.1:8000/api/v1/alarm-runs/active \
  -H "Authorization: Bearer $HUERISE_API_KEY"

curl -fsS "http://127.0.0.1:8000/api/v1/alarm-runs/$RUN_ID/cancel" \
  -H "Authorization: Bearer $HUERISE_API_KEY" \
  -H "Content-Type: application/json" -d '{"mode":"off"}'
```

`nextStartAt` and `nextWakeAt` are UTC instants. `wakeTime` is local to
`timezone`. Alarm responses include `lastWakeAt` and `lastResult`.
See [scheduling](configuration.md#scheduling-and-interruptions) for recovery
and handoff behaviour. Errors use Problem Details with a stable `code`.
A successful delete returns HTTP 204.
