from datetime import UTC, datetime, timedelta

import httpx2
import pytest
from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport
from fastmcp.utilities.asgi_transport import StreamingASGITransport

from huerise.features.sunrise.domain import Sunrise


@pytest.fixture
async def client(app, api):
    transport = StreamableHttpTransport(
        "http://testserver/api/v1/mcp/",
        headers={"Authorization": "Bearer test-api-key"},
        httpx_client_factory=lambda headers=None, timeout=None, auth=None, **options: (
            httpx2.AsyncClient(
                transport=StreamingASGITransport(app),
                headers=headers,
                timeout=timeout,
                auth=auth,
                **options,
            )
        ),
    )
    async with Client(transport) as client:
        yield client


async def test_mcp_and_http_share_alarms_and_bridge(client, api, bridge) -> None:
    tools = await client.list_tools()
    for tool in tools:
        assert "credentials" not in tool.input_schema.get("properties", {})
        assert tool.annotations is not None
        assert tool.annotations.read_only_hint == tool.name.startswith(
            ("huerise_list_", "huerise_get_")
        )
        assert tool.annotations.open_world_hint is False
        if tool.name == "huerise_skip_next":
            assert tool.annotations.idempotent_hint is False
    assert {tool.name for tool in tools} == {
        "huerise_get_status",
        "huerise_list_runs",
        "huerise_list_active_runs",
        "huerise_cancel_run",
        "huerise_snooze",
        "huerise_list_profiles",
        "huerise_list_scenes",
        "huerise_start",
        "huerise_list_alarms",
        "huerise_create_alarm",
        "huerise_update_alarm",
        "huerise_skip_next",
        "huerise_undo_skip",
        "huerise_delete_alarm",
    }
    status = await client.call_tool("huerise_get_status", {})
    assert status.structured_content["database"]
    assert not status.structured_content["scheduler"]
    profiles = await client.call_tool("huerise_list_profiles", {})
    assert "morning" in str(profiles.data)
    scenes = await client.call_tool("huerise_list_scenes", {})
    assert "Dawn" in str(scenes.data)
    await client.call_tool("huerise_start", {"sunrise": {"durationSeconds": 90}})
    assert bridge.starts == [Sunrise("morning", "Bedroom/Dawn", 90)]
    await client.call_tool(
        "huerise_create_alarm",
        {
            "alarm": {
                "wakeTime": "07:30",
                "timezone": "Europe/Berlin",
                "weekdays": ["mon", "fri"],
            }
        },
    )
    (alarm,) = (await api.get("/api/v1/alarms")).json()
    key = {"alarm_id": alarm["id"]}
    assert alarm["nextWakeAt"] == "2026-12-28T06:30:00Z"
    await client.call_tool(
        "huerise_update_alarm", {**key, "changes": {"wakeTime": "08:00"}}
    )
    await client.call_tool("huerise_skip_next", key)
    (upcoming,) = (await api.get("/api/v1/alarms")).json()
    assert upcoming["nextWakeAt"] == "2027-01-01T07:00:00Z"
    alarms = await client.call_tool("huerise_list_alarms", {})
    assert alarms.structured_content == {"result": [upcoming]}
    restored = await client.call_tool(
        "huerise_undo_skip", {**key, "expected_revision": upcoming["revision"]}
    )
    assert restored.structured_content["nextWakeAt"] == "2026-12-28T07:00:00Z"
    await client.call_tool("huerise_delete_alarm", key)
    assert (await api.get("/api/v1/alarms")).json() == []
    missing = await client.call_tool("huerise_delete_alarm", key, raise_on_error=False)
    assert missing.is_error
    assert "alarm_not_found" in str(missing.content)


async def test_mcp_controls_the_same_runs_as_http(
    client, api, clock, worker, claim, bridge
) -> None:
    created = await api.post(
        "/api/v1/alarms",
        json={"wakeTime": "07:30", "onDate": "2026-12-28", "timezone": "Europe/Berlin"},
    )
    alarm = created.json()
    clock.instant = datetime(2026, 12, 28, 6, tzinfo=UTC)
    run_id = await claim()
    await worker(run_id)
    clock.instant += timedelta(seconds=1)
    await worker(run_id)
    history = await client.call_tool(
        "huerise_list_runs", {"alarmId": alarm["id"], "limit": 1}
    )
    assert history.structured_content["result"][0]["id"] == str(run_id)
    result = await client.call_tool(
        "huerise_snooze", {"run_id": str(run_id), "options": {"minutes": 7}}
    )
    active = await client.call_tool("huerise_list_active_runs", {})
    (child,) = active.structured_content["result"]
    assert child["parentId"] == str(run_id)
    assert child["wakeAt"] == "2026-12-28T06:07:01Z"
    assert result.structured_content["id"] == child["id"]
    await client.call_tool("huerise_cancel_run", {"run_id": child["id"]})
    assert (await api.get("/api/v1/alarm-runs/active")).json() == []
    assert bridge.stops == ["off"]
    duplicate = await client.call_tool(
        "huerise_cancel_run", {"run_id": child["id"]}, raise_on_error=False
    )
    assert duplicate.is_error
    assert "run_inactive" in str(duplicate.content)
