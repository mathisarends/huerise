import asyncio
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest
from fastapi_canon import Scoped

from huerise.features.alarms.application import ClaimDue
from huerise.features.alarms.domain import Failure, RunStatus

START = datetime(2026, 12, 28, 6, tzinfo=UTC)
WAKE = START + timedelta(minutes=30)
ALARM = {"wakeTime": "07:30", "timezone": "Europe/Berlin", "onDate": "2026-12-28"}


@pytest.fixture
async def occurrence(api, clock, claim):
    saved = await api.post("/api/v1/alarms", json=ALARM)
    assert saved.status_code == 201
    assert await claim() is None
    clock.instant = START
    run_id = await claim()
    assert run_id
    return run_id


async def test_failed_claim_keeps_the_alarm_scheduled(api, app, clock, claim) -> None:
    saved = await api.post("/api/v1/alarms", json=ALARM)
    assert saved.status_code == 201
    clock.instant = START
    claims = await app.state.dishka_container.get(Scoped[ClaimDue])

    async def fail_before_commit() -> None:
        async with claims.open() as claim_due:
            assert await claim_due()
            raise ConnectionError

    with pytest.raises(ConnectionError):
        await fail_before_commit()

    assert (await api.get("/api/v1/alarms")).json() == [saved.json()]
    assert (await api.get("/api/v1/alarm-runs")).json() == []
    assert await claim()


async def test_two_dispatchers_and_a_restart_do_not_replay_a_fade(
    worker, occurrence, claim, clock, bridge, api
) -> None:
    assert await claim() == occurrence
    await asyncio.gather(worker(occurrence), worker(occurrence))
    assert len(bridge.dims) == 1
    assert await claim() is None
    clock.instant += timedelta(seconds=60)
    assert await claim() == occurrence
    await worker(occurrence)
    assert bridge.fades == [1740]
    clock.instant = WAKE
    bridge.readings = (replace(bridge.readings[0], brightness=85),)
    await worker(occurrence)
    run = await worker.access.get(occurrence)
    assert run.status == RunStatus.COMPLETED
    assert run.finished_at == WAKE
    assert await claim() is None
    (alarm,) = (await api.get("/api/v1/alarms")).json()
    assert not alarm["enabled"]
    assert alarm["lastResult"] == "started"


@pytest.mark.parametrize("failure", ["resolve", "unsent"])
async def test_safe_retry_survives_fresh_transactions(
    worker, occurrence, claim, clock, bridge, failure
) -> None:
    bridge.fail = failure
    await worker(occurrence)
    failed = await worker.access.get(occurrence)
    assert failed.last_error == Failure.BRIDGE_UNAVAILABLE
    assert failed.status == RunStatus.PENDING
    assert failed.next_check_at == START + timedelta(seconds=2)
    assert await claim() is None
    clock.instant = failed.next_check_at
    await worker(occurrence)
    failed = await worker.access.get(occurrence)
    assert failed.next_check_at == START + timedelta(seconds=7)
    clock.instant = failed.next_check_at
    bridge.fail = None
    await worker(occurrence)
    clock.instant += timedelta(seconds=1)
    await worker(occurrence)
    assert bridge.fades == [1792]


@pytest.fixture
async def last_attempt(worker, occurrence, clock, bridge, claim):
    bridge.fail = "resolve"
    for seconds_left in (32, 30, 25, 15):
        clock.instant = WAKE - timedelta(seconds=seconds_left)
        assert await claim() == occurrence
        await worker(occurrence)
    retry = await worker.access.get(occurrence)
    assert retry.next_check_at == WAKE - timedelta(seconds=3)
    clock.instant = retry.next_check_at
    return occurrence


async def test_bridge_recovers_just_before_wake(
    worker, last_attempt, clock, bridge
) -> None:
    bridge.fail = None
    await worker(last_attempt)
    clock.instant += timedelta(seconds=1)
    await worker(last_attempt)
    assert bridge.fades == [2]


async def test_last_attempt_does_not_loop_or_start_late(
    worker, last_attempt, clock, bridge, claim
) -> None:
    await worker(last_attempt)
    assert await claim() is None
    clock.instant = WAKE
    await worker(last_attempt)
    failed = await worker.access.get(last_attempt)
    assert failed.status == RunStatus.FAILED
    assert failed.last_error == Failure.BRIDGE_UNAVAILABLE
    assert not bridge.dims


@pytest.mark.parametrize("failure", ["dim", "fade"])
async def test_lost_acknowledgement_never_sends_a_second_dim(
    worker, occurrence, clock, bridge, failure
) -> None:
    bridge.fail = failure
    await worker(occurrence)
    if failure == "fade":
        clock.instant += timedelta(seconds=1)
        await worker(occurrence)
        bridge.readings = (replace(bridge.readings[0], brightness=25),)
    uncertain = await worker.access.get(occurrence)
    assert uncertain.last_error == Failure.BRIDGE_UNAVAILABLE
    bridge.fail = None
    clock.instant = uncertain.next_check_at
    await worker(occurrence)
    assert len(bridge.dims) == len(bridge.fades) == 1
    run = await worker.access.get(occurrence)
    assert run.status == RunStatus.RUNNING


async def test_second_write_fails_while_lights_stay_dim(
    worker, occurrence, clock, bridge
) -> None:
    await worker(occurrence)
    bridge.fail = "fade"
    clock.instant += timedelta(seconds=1)
    await worker(occurrence)
    bridge.fail = None
    clock.instant += timedelta(seconds=5)
    await worker(occurrence)
    assert bridge.fades == [1799, 1794]
    assert len(bridge.dims) == 1


async def test_off_during_settle_suppresses_second_command(
    worker, occurrence, clock, bridge
) -> None:
    await worker(occurrence)
    bridge.readings = (replace(bridge.readings[0], is_on=False),)
    clock.instant += timedelta(seconds=1)
    await worker(occurrence)
    assert not bridge.fades
    run = await worker.access.get(occurrence)
    assert run.status == RunStatus.INTERRUPTED


async def test_unreachable_lamp_is_not_reported_as_completed(
    worker, occurrence, clock, bridge
) -> None:
    await worker(occurrence)
    clock.instant += timedelta(seconds=1)
    await worker(occurrence)
    bridge.readings = (replace(bridge.readings[0], reachable=False),)
    clock.instant = WAKE + timedelta(seconds=12)
    await worker(occurrence)
    run = await worker.access.get(occurrence)
    assert run.status == RunStatus.FAILED
    assert run.last_error == Failure.UNREACHABLE
    assert len(bridge.fades) == 1


async def test_a_restart_long_after_dimming_does_not_turn_the_scene_up(
    worker, occurrence, clock, bridge
) -> None:
    await worker(occurrence)
    clock.instant = WAKE + timedelta(seconds=6)
    await worker(occurrence)
    run = await worker.access.get(occurrence)
    assert run.status == RunStatus.FAILED
    assert run.last_error == Failure.UNCONFIRMED
    assert not bridge.fades


@pytest.mark.parametrize(
    ("delay", "brightness", "expected"),
    [(5, 85, RunStatus.COMPLETED), (10, 1, RunStatus.FAILED)],
)
async def test_final_brightness_check_allows_a_short_reporting_delay(
    worker, occurrence, clock, bridge, delay, brightness, expected
) -> None:
    await worker(occurrence)
    clock.instant += timedelta(seconds=1)
    await worker(occurrence)
    clock.instant = WAKE
    await worker(occurrence)
    waiting = await worker.access.get(occurrence)
    assert waiting.status == RunStatus.RUNNING
    assert waiting.last_error == Failure.UNCONFIRMED
    bridge.readings = (replace(bridge.readings[0], brightness=brightness),)
    clock.instant = WAKE + timedelta(seconds=delay)
    await worker(occurrence)
    done = await worker.access.get(occurrence)
    assert done.status == expected
    assert done.next_check_at is None
    assert len(bridge.fades) == 1


async def test_queued_before_crash_and_reopened_after_wake(
    worker, occurrence, clock, bridge
) -> None:
    clock.instant = WAKE
    await worker(occurrence)
    assert not bridge.dims
    assert not bridge.fades
    run = await worker.access.get(occurrence)
    assert run.status == RunStatus.MISSED


async def test_schedule_missed_before_claim(api, claim, clock, bridge, worker) -> None:
    saved = await api.post("/api/v1/alarms", json=ALARM)
    assert saved.status_code == 201
    clock.instant = WAKE
    assert await claim() is None
    (alarm,) = (await api.get("/api/v1/alarms")).json()
    assert alarm["lastResult"] == "missed"
    assert not bridge.dims


async def test_invalid_scene_is_a_permanent_failure(
    api, claim, clock, worker, bridge
) -> None:
    saved = await api.post("/api/v1/alarms", json={**ALARM, "scene": "missing"})
    assert saved.status_code == 201
    clock.instant = START
    run_id = await claim()
    await worker(run_id)
    run = await worker.access.get(run_id)
    assert run.status == RunStatus.FAILED
    assert run.last_error == Failure.SCENE_NOT_FOUND
    assert await claim() is None
    assert not bridge.dims


async def test_event_requests_an_early_read_without_overriding_manual_changes(
    worker, occurrence, clock, bridge, claim
) -> None:
    await worker(occurrence)
    clock.instant += timedelta(seconds=1)
    await worker(occurrence)
    clock.instant += timedelta(seconds=15)
    bridge.readings = (replace(bridge.readings[0], brightness=40),)
    await worker(occurrence)
    await worker.access.recheck(UUID(int=21), clock.instant)
    assert await claim() is None
    bridge.readings = (replace(bridge.readings[0], brightness=12),)
    await worker.access.recheck(UUID(int=20), clock.instant)
    assert await claim() == occurrence
    await worker(occurrence)
    run = await worker.access.get(occurrence)
    assert run.status == RunStatus.INTERRUPTED
    assert len(bridge.dims) == len(bridge.fades) == 1
    assert not bridge.stops


async def test_retry_cannot_override_a_newer_manual_start(
    api, worker, occurrence, bridge, clock
) -> None:
    bridge.fail = "resolve"
    await worker(occurrence)
    clock.instant += timedelta(seconds=1)
    bridge.fail = None
    started = await api.post("/api/v1/sunrises", json={"durationSeconds": 60})
    assert started.status_code == 200
    clock.instant += timedelta(seconds=1)
    await worker(occurrence)
    run = await worker.access.get(occurrence)
    assert run.status == RunStatus.INTERRUPTED
    assert run.last_error == Failure.SUPERSEDED
    assert not bridge.dims
    (current,) = (await api.get("/api/v1/alarm-runs/active")).json()
    assert current["id"] == started.json()["runId"]


async def test_unrelated_targets_can_fade_at_the_same_time(
    api, worker, occurrence, bridge, clock
) -> None:
    await worker(occurrence)
    first = bridge.target
    clock.instant += timedelta(seconds=1)
    bridge.target = replace(
        first, scene_id=UUID(int=11), lamps=(replace(first.lamps[0], id=UUID(int=13)),)
    )
    started = await api.post(
        "/api/v1/sunrises", json={"scene": "Other", "durationSeconds": 60}
    )
    assert started.status_code == 200
    await worker(occurrence)
    assert len((await api.get("/api/v1/alarm-runs/active")).json()) == 2
    assert bridge.fades == [1799]
