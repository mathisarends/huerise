# Clients

Start Huerise with `uv run huerise serve` or Docker Compose. Clients use the same
server and SQLite database. Only the server talks to the Hue Bridge.

## MCP

Connect via Streamable HTTP at `http://127.0.0.1:8000/api/v1/mcp/`. Authenticate
every request with the Huerise bearer token. Discovery is protected as well.

| Tool | HTTP operation under `/api/v1` | MCP arguments |
| --- | --- | --- |
| `huerise_list_scenes` | `GET /scenes` | `{}` |
| `huerise_list_profiles` | `GET /profiles` | `{}` |
| `huerise_start` | `POST /sunrises` | `{"sunrise":{"profile":"weekend","durationSeconds":1200}}` |
| `huerise_list_alarms` | `GET /alarms` | `{}` |
| `huerise_create_alarm` | `POST /alarms` | `{"alarm":{"wakeTime":"07:30","timezone":"Europe/Berlin","weekdays":["mon","fri"],"scene":"Bedroom/Energize"}}` |
| `huerise_update_alarm` | `PATCH /alarms/{id}` | `{"alarm_id":"<uuid>","changes":{"wakeTime":"08:00"}}` |
| `huerise_skip_next` | `POST /alarms/{id}/skip-next` | `{"alarm_id":"<uuid>"}` |
| `huerise_delete_alarm` | `DELETE /alarms/{id}` | `{"alarm_id":"<uuid>"}` |

Use `{"sunrise":{}}` for the default profile. For a one-time alarm, replace
`weekdays` with `"onDate":"2030-07-14"` using a future local date.
Weekdays are `mon`, `tue`, `wed`, `thu`, `fri`, `sat`, `sun`.
Setting a date replaces the weekly schedule and setting weekdays replaces
the date. Changing the scene keeps the current duration. Selecting a profile
applies its scene and duration. You can override either duration with
`durationSeconds` in the same request. Set `enabled` to pause or resume.
A completed one-time alarm needs a future date to resume.

Test discovery and list alarms from Python with the key exported:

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

[Interactive API](http://127.0.0.1:8000/docs) · [OpenAPI document](../schema/openapi.json)

Send the inner `alarm`, `changes` or `sunrise` object as the JSON body.
HTTP clients get the alarm ID from the 201 response. Use that ID in the path.

```sh
curl -fsS http://127.0.0.1:8000/api/v1/alarms \
  -H "Authorization: Bearer $HUERISE_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"scene":"Bedroom/Energize","durationSeconds":1800,"wakeTime":"07:30","timezone":"Europe/Berlin","weekdays":["mon","tue","wed","thu","fri"]}'
```

`nextStartAt` and `nextWakeAt` are UTC instants. `wakeTime` is local to
`timezone`. Alarm responses include `lastWakeAt` and `lastResult`.
See [scheduling](configuration.md#scheduling-and-interruptions) for recovery
and handoff behaviour. Errors use Problem Details with a stable `code`.
A successful delete returns HTTP 204.

## CLI

Set `HUERISE_URL` and `HUERISE_API_KEY` in the environment or a local `.env`.
From the checkout, prefix these commands with `uv run`.

```sh
huerise profiles
huerise scenes
huerise start weekend --duration 20m
huerise alarms --json
huerise create-alarm --profile weekend --time 09:00 --timezone Europe/Berlin --weekdays sat sun
huerise create-alarm --scene "Bedroom/Relax" --time 08:15 --timezone Europe/Berlin --date 2030-07-14
huerise update-alarm "$ID" --time 08:30
huerise update-alarm "$ID" --no-enabled
huerise update-alarm "$ID" --enabled
huerise skip-next "$ID"
huerise delete-alarm "$ID"
```

`--json` on client commands keeps snake_case field names for scripts.
Errors go to stderr as `{"code": "...", "error": "..."}`. Exit codes are
0 for success, 1 for other failures, 2 for invalid input, 3 for missing or
conflicting resources, 4 for authentication or bridge setup and 5 for
connection or bridge failures.
