from datetime import UTC, datetime
from uuid import UUID

import pytest

from huerise.features.sunrise.domain import Sunrise

ROOT = "/api/v1"


def test_openapi_declares_bearer_authentication(app) -> None:
    schema = app.openapi()
    assert schema["components"]["securitySchemes"]["HueriseKey"]["scheme"] == "bearer"
    for path, methods in schema["paths"].items():
        if path.startswith(ROOT):
            for operation in methods.values():
                assert operation["security"] == [{"HueriseKey": []}]


@pytest.mark.parametrize("value", [None, "", "Bearer wrong", "Basic test-api-key"])
async def test_authentication_protects_reads_writes_and_mcp_discovery(
    api, bridge, value
) -> None:
    if value is None:
        del api.headers["Authorization"]
    else:
        api.headers["Authorization"] = value
    for method, path in [
        ("GET", "status"),
        ("GET", "profiles"),
        ("GET", "scenes"),
        ("POST", "sunrises"),
        ("GET", "alarms"),
        ("POST", "alarms"),
        ("POST", f"alarms/{UUID(int=42)}/undo-skip"),
        ("GET", "alarm-runs"),
        ("GET", "alarm-runs/active"),
        ("POST", f"alarm-runs/{UUID(int=42)}/cancel"),
        ("POST", f"alarm-runs/{UUID(int=42)}/snooze"),
    ]:
        result = await api.request(method, f"{ROOT}/{path}", json={})
        assert result.status_code == 401, result.text
        assert result.headers["www-authenticate"] == "Bearer"
        assert result.json()["code"] == "authentication_required"
    denied = await api.post(
        f"{ROOT}/mcp/", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
    )
    assert denied.status_code == 401, denied.text
    assert not bridge.starts


async def test_http_lists_profiles_and_scenes_and_starts_a_sunrise(api, bridge) -> None:
    profiles = await api.get(f"{ROOT}/profiles")
    scenes = await api.get(f"{ROOT}/scenes")
    started = await api.post(f"{ROOT}/sunrises", json={"durationSeconds": 45})
    assert profiles.status_code == scenes.status_code == started.status_code == 200
    assert profiles.json()[0]["name"] == "morning"
    assert scenes.json()[0]["id"] == str(UUID(int=10))
    assert scenes.json()[0]["lights"] == [
        {"brightness": 85, "colorX": None, "colorY": None, "mirek": None}
    ]
    assert started.json()["profile"] == "morning"
    assert started.json()["durationSeconds"] == 45
    assert bridge.starts == [Sunrise("morning", "Bedroom/Dawn", 45)]


async def test_one_time_alarm_wire_contract(api) -> None:
    result = await api.post(
        f"{ROOT}/alarms",
        json={"onDate": "2026-12-28", "wakeTime": "07:30", "timezone": "Europe/Berlin"},
    )
    assert result.status_code == 201, result.text
    alarm = result.json()
    assert alarm["nextStartAt"] == "2026-12-28T06:00:00Z"
    assert alarm["nextWakeAt"] == "2026-12-28T06:30:00Z"
    assert alarm["enabled"]
    assert alarm["scene"] == "Bedroom/Dawn"
    assert (await api.get(f"{ROOT}/alarms")).json() == [alarm]
    url = f"{ROOT}/alarms/{alarm['id']}"
    updated = (await api.patch(url, json={"durationSeconds": 60})).json()
    assert updated["nextStartAt"] == "2026-12-28T06:29:00Z"
    skipped = (await api.post(f"{url}/skip-next")).json()
    assert skipped["lastResult"] == "skipped"
    assert not skipped["enabled"]
    again = await api.post(f"{url}/skip-next")
    assert again.status_code == 409
    assert again.json()["code"] == "no_next_occurrence"
    assert (await api.delete(url)).status_code == 204
    assert (await api.delete(url)).status_code == 404
    assert (await api.get(f"{ROOT}/alarms")).json() == []


async def test_alarm_name_is_optional_editable_and_kept_in_history(api) -> None:
    body = {"wakeTime": "07:30", "timezone": "UTC", "weekdays": ["mon"]}
    created = await api.post(f"{ROOT}/alarms", json={**body, "name": "  Früh & spät  "})
    alarm = created.json()
    assert alarm["name"] == "Früh & spät"
    url = f"{ROOT}/alarms/{alarm['id']}"
    assert (await api.patch(url, json={"name": "x" * 65})).status_code == 422
    skipped = (await api.post(f"{url}/skip-next")).json()
    assert skipped["name"] == alarm["name"]
    edited = (await api.patch(url, json={"name": "Kaffee"})).json()
    assert edited["name"] == "Kaffee"
    assert edited["nextWakeAt"] == skipped["nextWakeAt"]
    assert (await api.patch(url, json={"enabled": False})).json()["name"] == "Kaffee"
    assert (await api.patch(url, json={"name": "  "})).json()["name"] is None
    await api.delete(url)
    (run,) = (await api.get(f"{ROOT}/alarm-runs")).json()
    assert run["alarmName"] == alarm["name"]


async def test_stale_actions_cannot_change_or_delete_an_updated_alarm(api) -> None:
    body = {"wakeTime": "07:30", "timezone": "UTC", "weekdays": ["mon"]}
    original = (await api.post(f"{ROOT}/alarms", json=body)).json()
    url = f"{ROOT}/alarms/{original['id']}"
    first = {"expectedRevision": original["revision"]}
    edited = (await api.patch(url, params=first, json={"name": "Kaffee"})).json()
    assert edited["revision"] > original["revision"]
    for stale in (
        await api.patch(url, params=first, json={"wakeTime": "08:00"}),
        await api.post(f"{url}/skip-next", params=first),
        await api.delete(url, params=first),
    ):
        assert stale.status_code == 409, stale.text
        assert stale.json()["code"] == "alarm_changed"
    assert (await api.get(f"{ROOT}/alarms")).json() == [edited]
    assert (await api.get(f"{ROOT}/alarm-runs")).json() == []
    current = {"expectedRevision": edited["revision"]}
    assert (await api.delete(url, params=current)).status_code == 204
    assert (await api.delete(url, params=current)).status_code == 404


@pytest.mark.parametrize(
    "plan",
    [{"weekdays": ["mon", "fri"]}, {"onDate": "2026-12-28"}],
    ids=["weekly", "once"],
)
async def test_undo_skip_restores_the_original_wake_and_history(api, plan) -> None:
    body = {"wakeTime": "07:30", "timezone": "UTC", **plan}
    alarm = (await api.post(f"{ROOT}/alarms", json=body)).json()
    url = f"{ROOT}/alarms/{alarm['id']}"
    skipped = (await api.post(f"{url}/skip-next")).json()
    assert skipped["skippedWakeAt"] == alarm["nextWakeAt"]
    stale = await api.post(
        f"{url}/undo-skip", params={"expectedRevision": alarm["revision"]}
    )
    assert stale.json()["code"] == "alarm_changed"
    restored = (await api.post(f"{url}/undo-skip")).json()
    assert restored["nextWakeAt"] == alarm["nextWakeAt"]
    assert restored["nextStartAt"] == alarm["nextStartAt"]
    assert restored["skippedWakeAt"] is None
    assert restored["enabled"]
    assert (await api.post(f"{url}/undo-skip")).json()[
        "code"
    ] == "no_skipped_occurrence"
    (run,) = (await api.get(f"{ROOT}/alarm-runs")).json()
    assert run["status"] == "restored"
    assert (await api.get(f"{ROOT}/alarm-runs/active")).json() == []


@pytest.mark.parametrize(
    "change", [{"enabled": False}, {"wakeTime": "08:00"}], ids=["paused", "changed"]
)
async def test_undo_cannot_reenable_paused_or_changed_occurrences(api, change) -> None:
    body = {"wakeTime": "07:30", "timezone": "UTC", "weekdays": ["mon"]}
    alarm = (await api.post(f"{ROOT}/alarms", json=body)).json()
    url = f"{ROOT}/alarms/{alarm['id']}"
    await api.post(f"{url}/skip-next")
    before = (await api.patch(url, json=change)).json()
    assert before["skippedWakeAt"] is None
    assert (await api.post(f"{url}/undo-skip")).status_code == 409
    assert (await api.get(f"{ROOT}/alarms")).json() == [before]


async def test_undo_rejects_elapsed_occurrences(api, clock) -> None:
    body = {"wakeTime": "07:30", "timezone": "UTC", "weekdays": ["mon"]}
    alarm = (await api.post(f"{ROOT}/alarms", json=body)).json()
    url = f"{ROOT}/alarms/{alarm['id']}"
    before = (await api.post(f"{url}/skip-next")).json()
    clock.instant = datetime(2026, 12, 28, 7, 30, tzinfo=UTC)
    denied = await api.post(f"{url}/undo-skip")
    assert denied.status_code == 409
    assert denied.json()["code"] == "no_skipped_occurrence"
    assert (await api.get(f"{ROOT}/alarms")).json() == [before]


async def test_scene_update_keeps_the_fade_until_a_profile_is_selected(api) -> None:
    created = await api.post(
        f"{ROOT}/alarms",
        json={
            "profile": "morning",
            "durationSeconds": 900,
            "wakeTime": "07:30",
            "timezone": "Europe/Berlin",
            "weekdays": ["mon"],
        },
    )
    alarm = created.json()
    url = f"{ROOT}/alarms/{alarm['id']}"
    direct = (await api.patch(url, json={"scene": "Bedroom/Relax"})).json()
    assert direct["profile"] is None
    assert direct["scene"] == "Bedroom/Relax"
    assert direct["durationSeconds"] == 900
    assert direct["nextStartAt"] == alarm["nextStartAt"]
    profile = (await api.patch(url, json={"profile": "morning"})).json()
    assert profile["scene"] == "Bedroom/Dawn"
    assert profile["durationSeconds"] == 1800


@pytest.mark.parametrize(
    ("path", "body", "code"),
    [
        ("sunrises", {"durationSeconds": 6001}, "validation_error"),
        ("sunrises", {"profile": "missing"}, "profile_not_found"),
        ("sunrises", {"profile": "morning", "scene": "Else"}, "invalid_sunrise"),
        (
            "alarms",
            {"wakeTime": "07:00", "timezone": "UTC", "onDate": "2020-12-12"},
            "invalid_schedule",
        ),
        ("alarms", {"wakeTime": "07:00", "timezone": "UTC"}, "invalid_schedule"),
        (
            "alarms",
            {"wakeTime": "07:00", "timezone": "UTC", "weekdays": ["mon", "mon"]},
            "invalid_schedule",
        ),
        (
            "alarms",
            {"wakeTime": "07:00", "timezone": "bad", "weekdays": ["tue"]},
            "invalid_schedule",
        ),
        (
            "alarms",
            {"wakeTime": "07:00", "timezone": "a" * 300, "weekdays": ["tue"]},
            "invalid_schedule",
        ),
    ],
)
async def test_invalid_requests_are_side_effect_free(
    api, bridge, path, body, code
) -> None:
    result = await api.post(f"{ROOT}/{path}", json=body)
    assert result.status_code in {404, 422}, result.text
    assert result.headers["content-type"].startswith("application/problem+json")
    assert result.json()["code"] == code
    assert not bridge.starts
    assert (await api.get(f"{ROOT}/alarms")).json() == []
