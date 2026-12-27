from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest

ROOT = "/api/v1/alarm-runs"
ALARMS = "/api/v1/alarms"
START = datetime(2026, 12, 28, 6, tzinfo=UTC)
ALARM = {
    "name": "Arbeit",
    "wakeTime": "07:30",
    "weekdays": ["mon", "tue"],
    "timezone": "Europe/Berlin",
}


@pytest.fixture
async def active_id(api, claim, worker, clock):
    created = await api.post(ALARMS, json=ALARM)
    assert created.status_code == 201
    clock.instant = START
    run_id = await claim()
    await worker(run_id)
    clock.instant += timedelta(seconds=1)
    await worker(run_id)
    return run_id


@pytest.mark.parametrize("mode", ["off", "hold", "finish"])
async def test_cancel_does_not_consume_tomorrow(
    api, active_id, mode, bridge, worker
) -> None:
    (active,) = (await api.get(f"{ROOT}/active")).json()
    assert active["id"] == str(active_id)
    assert active["status"] == "running"
    stop = f"{ROOT}/{active_id}/cancel"
    result = await api.post(stop, json={"mode": mode})
    assert result.status_code == 200, result.text
    assert result.json()["status"] == "cancelled"
    assert (await api.get(f"{ROOT}/active")).json() == []
    (alarm,) = (await api.get(ALARMS)).json()
    assert alarm["nextWakeAt"] == "2026-12-29T06:30:00Z"
    assert (await api.post(stop)).status_code == 409
    await worker(active_id)
    assert bridge.stops == [mode]
    assert len(bridge.fades) == 1
    assert (await api.get(ROOT, params={"alarmId": str(UUID(int=0))})).json() == []
    history = await api.get(ROOT, params={"alarmId": alarm["id"]})
    assert history.json() == [result.json()]


async def test_cancel_after_dimming_prevents_queued_fade(
    api, worker, claim, clock, bridge
) -> None:
    await api.post(ALARMS, json=ALARM)
    clock.instant = START
    run_id = await claim()
    await worker(run_id)
    assert len(bridge.dims) == 1
    result = await api.post(f"{ROOT}/{run_id}/cancel")
    assert result.status_code == 200, result.text
    clock.instant += timedelta(seconds=1)
    await worker(run_id)
    assert not bridge.fades
    assert bridge.stops == ["off"]


async def test_snooze_survives_deleted_alarm_and_runs_once(
    api, active_id, bridge, claim, worker, clock
) -> None:
    (alarm,) = (await api.get(ALARMS)).json()
    await api.delete(f"{ALARMS}/{alarm['id']}")
    url = f"{ROOT}/{active_id}/snooze"
    child = await api.post(url, json={"minutes": 5})
    assert child.status_code == 201, child.text
    assert child.json()["parentId"] == str(active_id)
    assert child.json()["alarmName"] == "Arbeit"
    assert child.json()["durationSeconds"] == 30
    assert (await api.post(url, json={"minutes": 5})).status_code == 409
    assert bridge.stops == ["off"]
    assert await claim() is None
    clock.instant += timedelta(seconds=270)
    next_id = await claim()
    assert str(next_id) == child.json()["id"]
    await worker(next_id)
    clock.instant += timedelta(seconds=1)
    await worker(next_id)
    assert len(bridge.dims) == 2
    assert bridge.fades == [1799, 29]
    assert (await api.get(ALARMS)).json() == []


async def test_failed_stop_is_visible_and_never_arms_a_snooze(
    api, active_id, bridge, claim
) -> None:
    bridge.fail = "stop"
    result = await api.post(f"{ROOT}/{active_id}/snooze", json={"minutes": 9})
    assert result.status_code == 502
    assert result.json()["code"] == "stop_unconfirmed"
    assert not (await api.get(f"{ROOT}/active")).json()
    (run,) = (await api.get(ROOT)).json()
    assert run["lastError"] == "stop_unconfirmed"
    assert await claim() is None


async def test_run_validation_and_expired_controls_leave_lamps_untouched(
    api, active_id, clock, bridge
) -> None:
    assert (await api.get(ROOT, params={"limit": 201})).status_code == 422
    assert (await api.post(f"{ROOT}/{UUID(int=0)}/cancel")).status_code == 404
    assert (
        await api.post(f"{ROOT}/{active_id}/cancel", json={"mode": "flashing"})
    ).status_code == 422
    assert (
        await api.post(f"{ROOT}/{active_id}/snooze", json={"minutes": 0})
    ).status_code == 422
    clock.instant = START + timedelta(minutes=31)
    assert (await api.post(f"{ROOT}/{active_id}/cancel")).status_code == 409
    assert not bridge.stops


async def test_stalled_scheduler_and_failed_runs_are_visible(
    api, clock, claim, worker, bridge
) -> None:
    created = await api.post(ALARMS, json={**ALARM, "scene": "missing"})
    assert created.status_code == 201
    initial = (await api.get("/api/v1/status")).json()
    assert initial["database"] and initial["bridge"]
    assert not initial["ready"] and not initial["scheduler"]
    assert initial["nextStartAt"] == "2026-12-28T06:00:00Z"
    assert initial["lastFailureAt"] is None
    clock.instant = START
    run_id = await claim()
    await worker(run_id)
    status = (await api.get("/api/v1/status")).json()
    assert status["lastFailureAt"] == "2026-12-28T06:00:00Z"
    assert not bridge.dims


async def test_manual_sunrise_can_be_cancelled_like_a_scheduled_run(
    api, bridge
) -> None:
    result = await api.post("/api/v1/sunrises", json={"durationSeconds": 90})
    assert result.status_code == 200, result.text
    assert result.json()["endsAt"] == "2026-12-27T21:01:30Z"
    run_id = result.json()["runId"]
    (active,) = (await api.get(f"{ROOT}/active")).json()
    assert active["id"] == run_id and active["alarmId"] is None
    assert (await api.post(f"{ROOT}/{run_id}/cancel")).status_code == 200
    assert bridge.stops == ["off"]
    assert not (await api.get(ALARMS)).json()


async def test_replacing_a_sunrise_invalidates_its_old_stop_button(
    api, active_id, bridge
) -> None:
    result = await api.post("/api/v1/sunrises", json={"durationSeconds": 180})
    assert result.status_code == 200, result.text
    assert (await api.post(f"{ROOT}/{active_id}/cancel")).status_code == 409
    (active,) = (await api.get(f"{ROOT}/active")).json()
    assert active["id"] == result.json()["runId"]
    assert not bridge.stops
