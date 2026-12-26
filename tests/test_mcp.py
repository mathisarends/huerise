import httpx2
from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport
from fastmcp.utilities.asgi_transport import StreamingASGITransport

from huerise.features.sunrise.domain.model import Sunrise


async def test_mcp_and_http_share_alarms_and_bridge(app, api, bridge) -> None:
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
        tools = await client.list_tools()
        for tool in tools:
            assert tool.annotations is not None
            assert tool.annotations.read_only_hint == tool.name.startswith(
                "huerise_list_"
            )
            assert tool.annotations.open_world_hint is False
            if tool.name == "huerise_skip_next":
                assert tool.annotations.idempotent_hint is False
        assert {tool.name for tool in tools} == {
            "huerise_list_profiles",
            "huerise_list_scenes",
            "huerise_start",
            "huerise_list_alarms",
            "huerise_create_alarm",
            "huerise_update_alarm",
            "huerise_skip_next",
            "huerise_delete_alarm",
        }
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
        await client.call_tool("huerise_delete_alarm", key)
        assert (await api.get("/api/v1/alarms")).json() == []
        missing = await client.call_tool(
            "huerise_delete_alarm", key, raise_on_error=False
        )
        assert missing.is_error
        assert "alarm_not_found" in str(missing.content)
