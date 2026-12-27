import asyncio
import json
from uuid import UUID

import httpx2
import pytest
from hueify import Hue

from huerise.features.sunrise.domain import (
    BridgeUnavailable,
    Lamp,
    Reading,
    StopMode,
    Target,
    UnknownScene,
)
from huerise.features.sunrise.infrastructure.bridge import HueBridge

LIGHT_ID = UUID(int=1)
SCENE_ID = UUID(int=2)
OWNER = {"rid": str(UUID(int=3)), "rtype": "device"}
LIGHT = {
    "type": "light",
    "id": str(LIGHT_ID),
    "owner": OWNER,
    "metadata": {"name": "Bed"},
    "on": {"on": True},
    "dimming": {"brightness": 48},
}
ACTION = {
    "target": {"rid": str(LIGHT_ID), "rtype": "light"},
    "action": {"on": {"on": True}, "dimming": {"brightness": 80}},
}
SCENE = {
    "type": "scene",
    "id": str(SCENE_ID),
    "metadata": {"name": "Sun"},
    "group": {"rid": str(UUID(int=4)), "rtype": "room"},
    "actions": [
        ACTION,
        {
            "target": {"rid": str(UUID(int=10)), "rtype": "light"},
            "action": {"on": {"on": False}},
        },
    ],
}
LINK = {
    "type": "zigbee_connectivity",
    "owner": OWNER,
    "id": str(UUID(int=5)),
    "status": "connected",
}
TARGET = Target(SCENE_ID, (Lamp(LIGHT_ID, 80),))


class Hardware:
    def __init__(self) -> None:
        self.writes = []
        self.fail_first = False
        self.scene = SCENE
        self.link = LINK

    def send(self, request: httpx2.Request) -> httpx2.Response:
        path = request.url.path.removeprefix("/clip/v2/resource/")
        if request.method == "PUT":
            self.writes.append((path, json.loads(request.content)))
            if self.fail_first and len(self.writes) == 1:
                raise httpx2.ReadTimeout("no answer")
            return httpx2.Response(200, json={"data": [], "errors": []})
        resources = {
            "light": [LIGHT, {**LIGHT, "id": str(UUID(int=10))}],
            f"scene/{SCENE_ID}": [self.scene],
            "zigbee_connectivity": [self.link],
        }
        return httpx2.Response(200, json={"data": resources[path], "errors": []})


@pytest.fixture
def hardware() -> Hardware:
    return Hardware()


@pytest.fixture
async def adapter(hardware):
    async with Hue(
        "192.0.2.1", "x" * 40, transport=httpx2.MockTransport(hardware.send)
    ) as hue:
        yield HueBridge(hue)


async def test_resolve_only_captures_lights_the_scene_turns_on(adapter) -> None:
    target = await adapter.resolve(str(SCENE_ID))
    assert target == TARGET
    assert await adapter.observe(target) == (
        Reading(LIGHT_ID, is_on=True, brightness=48, reachable=True),
    )


async def test_offline_lamp_is_marked_even_when_bridge_returns_cached_state(
    adapter, hardware
) -> None:
    hardware.link = {**LINK, "status": "connectivity_issue"}
    (reading,) = await adapter.observe(TARGET)
    assert not reading.reachable


@pytest.mark.parametrize(
    ("mode", "resource", "payload"),
    [
        (
            StopMode.OFF,
            f"light/{LIGHT_ID}",
            {"on": {"on": False}, "dynamics": {"duration": 0}},
        ),
        (
            StopMode.HOLD,
            f"light/{LIGHT_ID}",
            {"dimming": {"brightness": 48}, "dynamics": {"duration": 0}},
        ),
        (
            StopMode.FINISH,
            f"scene/{SCENE_ID}",
            {"recall": {"action": "active", "duration": 0}},
        ),
    ],
    ids=["off", "hold", "finish"],
)
async def test_stop_controls_only_scene_targets(
    adapter, hardware, mode, resource, payload
) -> None:
    await adapter.stop(TARGET, mode)
    assert hardware.writes == [(resource, payload)]


async def test_edited_scene_does_not_redirect_a_fade(adapter, hardware) -> None:
    hardware.scene = {
        **SCENE,
        "actions": [{**ACTION, "target": {"rid": str(UUID(int=77)), "rtype": "light"}}],
    }
    with pytest.raises(UnknownScene):
        await adapter.fade(TARGET, 300)
    assert not hardware.writes


async def test_failed_connection_is_distinct_from_lost_reply() -> None:
    def fail(request):
        raise httpx2.ConnectTimeout("unavailable")

    async with Hue("192.0.2.1", "x" * 40, transport=httpx2.MockTransport(fail)) as hue:
        with pytest.raises(BridgeUnavailable) as error:
            await HueBridge(hue).dim(TARGET)
        assert error.value.unsent


async def test_event_stream_reports_off_after_normal_fade_progress() -> None:
    async def stream():
        for change in (
            {"dimming": {"brightness": 30}},
            {"dimming": {"brightness": 50}},
            {"on": {"on": False}},
        ):
            event = {"type": "light", "id": str(LIGHT_ID), **change}
            message = json.dumps([{"type": "update", "data": [event]}])
            yield f"data: {message}\n\n".encode()
        await asyncio.Event().wait()

    def send(request):
        assert request.url.path == "/eventstream/clip/v2"
        return httpx2.Response(
            200, headers={"content-type": "text/event-stream"}, content=stream()
        )

    async with Hue("192.0.2.1", "x" * 40, transport=httpx2.MockTransport(send)) as hue:
        events = HueBridge(hue).changes()
        async with asyncio.timeout(3):
            assert await anext(events) == LIGHT_ID
        await events.aclose()


async def test_stop_attempts_the_remaining_lamps_after_one_timeout(
    adapter, hardware
) -> None:
    hardware.fail_first = True
    other = Lamp(UUID(int=42), 60)
    target = Target(SCENE_ID, (*TARGET.lamps, other))
    with pytest.raises(BridgeUnavailable):
        await adapter.stop(target, StopMode.OFF)
    assert [resource for resource, _ in hardware.writes] == [
        f"light/{LIGHT_ID}",
        f"light/{other.id}",
    ]


async def test_hold_cannot_confirm_an_unreachable_light(adapter, hardware) -> None:
    hardware.link = {**LINK, "status": "disconnected"}
    with pytest.raises(BridgeUnavailable):
        await adapter.stop(TARGET, StopMode.HOLD)
    assert not hardware.writes
