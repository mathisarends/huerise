import asyncio
import json
from unittest.mock import AsyncMock
from uuid import UUID

import httpx2
import pytest
from hueify import Hue

from huerise.features.sunrise.domain import (
    AmbiguousScene,
    BridgeNotConfigured,
    BridgeUnavailable,
    Scene,
    SceneLight,
    Sunrise,
    SunriseInterrupted,
    UnknownScene,
)
from huerise.features.sunrise.infrastructure import bridge as adapter
from huerise.features.sunrise.infrastructure.bridge import HueBridge

ROOM = {
    "type": "room",
    "id": str(UUID(int=1)),
    "metadata": {"name": "Bedroom", "archetype": "bedroom"},
}
SCENE = {
    "type": "scene",
    "id": str(UUID(int=2)),
    "metadata": {"name": "Relax"},
    "actions": [
        {
            "target": {"rid": str(UUID(int=20)), "rtype": "light"},
            "action": {"on": {"on": True}, "dimming": {"brightness": 85}},
        }
    ],
    "group": {"rid": ROOM["id"], "rtype": "room"},
}


class Wire:
    def __init__(self) -> None:
        self.writes: list[dict] = []
        self.scenes: list[dict] = [SCENE]
        self.fail_on: int | None = None
        self.light_on = True

    def send(self, request: httpx2.Request) -> httpx2.Response:
        if request.method == "PUT":
            assert request.url.path == f"/clip/v2/resource/scene/{SCENE['id']}"
            self.writes.append(json.loads(request.content))
            if len(self.writes) == self.fail_on:
                raise httpx2.ConnectError("unreachable")
            return httpx2.Response(200, json={"data": [], "errors": []})
        resources = {
            "room": [ROOM],
            "zone": [],
            "light": [
                {
                    "type": "light",
                    "id": str(UUID(int=20)),
                    "owner": {"rid": str(UUID(int=21)), "rtype": "device"},
                    "metadata": {"name": "Bed"},
                    "on": {"on": self.light_on},
                    "dimming": {"brightness": 1},
                }
            ],
            "zigbee_connectivity": [],
            "scene": self.scenes,
            SCENE["id"]: self.scenes,
        }
        return httpx2.Response(
            200, json={"data": resources[request.url.path.split("/")[-1]], "errors": []}
        )

    def client(self) -> Hue:
        return Hue("192.0.2.1", "x" * 40, transport=httpx2.MockTransport(self.send))


@pytest.mark.parametrize("target", ["Bedroom/Relax", "relax", SCENE["id"]])
async def test_two_recalls_leave_the_fade_to_the_bridge(
    monkeypatch, target: str
) -> None:
    wait = AsyncMock(spec=asyncio.sleep)
    monkeypatch.setattr(adapter, "sleep", wait)
    monkeypatch.setattr(adapter, "monotonic", lambda: 10)
    wire = Wire()
    async with wire.client() as hue:
        bridge = HueBridge(hue)
        assert await bridge.list_scenes() == [
            Scene(UUID(int=2), "Relax", "Bedroom", "room", (SceneLight(85),))
        ]
        result = await bridge.start(Sunrise("weekend", target, 2700))
        assert result.scene_id == UUID(int=2)
    wait.assert_awaited_once_with(1)
    assert wire.writes == [
        {"recall": {"action": "active", "duration": 0, "dimming": {"brightness": 1}}},
        {"recall": {"action": "active", "duration": 2700000}},
    ]


async def test_scene_listing_only_previews_explicit_on_actions_without_recall() -> None:
    wire = Wire()
    actions = [
        {"on": {"on": True}, "color": {"xy": {"x": 0.4, "y": 0.3}}},
        {
            "on": {"on": True},
            "dimming": {"brightness": 42},
            "color_temperature": {"mirek": 300},
        },
        {"on": {"on": False}, "dimming": {"brightness": 100}},
        {"dimming": {"brightness": 80}},
    ]
    wire.scenes = [
        {
            **SCENE,
            "actions": [
                {
                    "target": {"rid": str(UUID(int=20 + i)), "rtype": "light"},
                    "action": action,
                }
                for i, action in enumerate(actions)
            ],
        }
    ]
    async with wire.client() as hue:
        (scene,) = await HueBridge(hue).list_scenes()
    assert scene.lights == (SceneLight(None, 0.4, 0.3), SceneLight(42, mirek=300))
    assert not wire.writes


async def test_missing_and_ambiguous_names_leave_lights_untouched() -> None:
    wire = Wire()
    wire.scenes.append({**SCENE, "id": str(UUID(int=4))})
    async with wire.client() as hue:
        bridge = HueBridge(hue)
        with pytest.raises(UnknownScene):
            await bridge.start(Sunrise(None, "Other", 30))
        with pytest.raises(AmbiguousScene):
            await bridge.start(Sunrise(None, "Relax", 30))
    assert not wire.writes


async def test_no_fade_after_dim_failure() -> None:
    wire = Wire()
    wire.fail_on = 1
    async with wire.client() as hue:
        with pytest.raises(BridgeUnavailable):
            await HueBridge(hue).start(Sunrise(None, "Relax", 30))
    assert len(wire.writes) == 1
    with pytest.raises(BridgeNotConfigured):
        await HueBridge(None).list_scenes()


async def test_concurrent_starts_keep_recalls_paired_and_spaced(monkeypatch) -> None:
    wire = Wire()
    waits = []

    async def pause(seconds: float) -> None:
        waits.append(seconds)
        await asyncio.sleep(0)

    monkeypatch.setattr(adapter, "sleep", pause)
    monkeypatch.setattr(adapter, "monotonic", lambda: 5)
    async with wire.client() as hue:
        bridge = HueBridge(hue)
        await asyncio.gather(
            bridge.start(Sunrise(None, "Relax", 30)),
            bridge.start(Sunrise(None, "Relax", 90)),
        )
    assert waits == [1, 1, 1]
    assert [w["recall"]["duration"] for w in wire.writes] == [0, 30000, 0, 90000]


async def test_manual_off_between_immediate_recalls_is_respected(monkeypatch) -> None:
    wire = Wire()

    async def manual_off(seconds):
        wire.light_on = False

    monkeypatch.setattr(adapter, "sleep", manual_off)
    async with wire.client() as hue:
        with pytest.raises(SunriseInterrupted):
            await HueBridge(hue).start(Sunrise(None, "Relax", 30))
    assert len(wire.writes) == 1
