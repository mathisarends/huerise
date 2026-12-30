from typing import Annotated

from fastapi import Query
from fastapi_canon import CanonResponse, Inject, Router

from huerise.features.alarms.application import AlarmService
from huerise.features.alarms.domain import AlarmId, AlarmRepository, Schedule
from huerise.features.sunrise.presentation import errors as sunrise_errors
from huerise.presentation import bearer, signed_in

from . import errors
from .mapper import to_changes, to_response
from .schema import (
    AlarmResponse,
    CreateAlarm,
    UpdateAlarm,
)

router = Router(
    namespace="huerise",
    prefix="/alarms",
    tags=["alarms"],
    requires=signed_in,
)
mcp = router.mcp

type _Revision = Annotated[
    int | None,
    Query(
        alias="expectedRevision", ge=0, description="Reject stale edits with HTTP 409."
    ),
]


@router.get("", dependencies=[bearer])
@mcp.tool(
    annotations={"readOnlyHint": True, "openWorldHint": False},
    description="List alarms with upcoming times and last outcomes.",
)
async def list_alarms(alarms: Inject[AlarmRepository]) -> list[AlarmResponse]:
    return [to_response(alarm) for alarm in await alarms.list_alarms()]


@router.post(
    "",
    status_code=201,
    raises=[
        sunrise_errors.PROFILES_INVALID,
        sunrise_errors.PROFILE_MISSING,
        sunrise_errors.INVALID_SUNRISE,
        errors.BAD_SCHEDULE,
    ],
    dependencies=[bearer],
)
@mcp.tool(
    raises=[
        sunrise_errors.PROFILES_INVALID,
        sunrise_errors.PROFILE_MISSING,
        sunrise_errors.INVALID_SUNRISE,
        errors.BAD_SCHEDULE,
    ],
    annotations={
        "readOnlyHint": False,
        "destructiveHint": False,
        "idempotentHint": False,
        "openWorldHint": False,
    },
    description="Schedule a sunrise by local wake time, date or weekdays and scene.",
)
async def create_alarm(
    alarm: CreateAlarm, service: Inject[AlarmService]
) -> AlarmResponse:
    schedule = Schedule(alarm.wake_time, alarm.timezone, alarm.on_date, alarm.weekdays)
    created = await service.create(
        schedule,
        name=alarm.name,
        profile=alarm.profile,
        scene=alarm.scene,
        duration_seconds=alarm.duration_seconds,
        enabled=alarm.enabled,
    )
    return to_response(created)


@router.patch(
    "/{alarm_id}",
    raises=[
        sunrise_errors.PROFILES_INVALID,
        sunrise_errors.PROFILE_MISSING,
        sunrise_errors.INVALID_SUNRISE,
        errors.BAD_SCHEDULE,
        errors.ALARM_MISSING,
        errors.ALARM_CHANGED,
    ],
    dependencies=[bearer],
)
@mcp.tool(
    raises=[
        sunrise_errors.PROFILES_INVALID,
        sunrise_errors.PROFILE_MISSING,
        sunrise_errors.INVALID_SUNRISE,
        errors.BAD_SCHEDULE,
        errors.ALARM_MISSING,
        errors.ALARM_CHANGED,
    ],
    annotations={
        "readOnlyHint": False,
        "destructiveHint": True,
        "openWorldHint": False,
    },
    description="Edit supplied fields. Use enabled to pause or resume a schedule.",
)
async def update_alarm(
    alarm_id: AlarmId,
    changes: UpdateAlarm,
    service: Inject[AlarmService],
    expected_revision: _Revision = None,
) -> AlarmResponse:
    updated = await service.update(
        alarm_id, to_changes(changes), expected_revision=expected_revision
    )
    return to_response(updated)


@router.delete(
    "/{alarm_id}",
    response=CanonResponse.empty(),
    raises=[errors.ALARM_MISSING, errors.ALARM_CHANGED],
    dependencies=[bearer],
)
@mcp.tool(
    raises=[errors.ALARM_MISSING, errors.ALARM_CHANGED],
    annotations={
        "readOnlyHint": False,
        "destructiveHint": True,
        "idempotentHint": True,
        "openWorldHint": False,
    },
    description="Delete a schedule and leave any running sunrise alone.",
)
async def delete_alarm(
    alarm_id: AlarmId,
    service: Inject[AlarmService],
    expected_revision: _Revision = None,
) -> None:
    await service.delete(alarm_id, expected_revision=expected_revision)


@router.post(
    "/{alarm_id}/skip-next",
    raises=[errors.ALARM_MISSING, errors.ALARM_CHANGED, errors.NO_NEXT],
    dependencies=[bearer],
)
@mcp.tool(
    raises=[errors.ALARM_MISSING, errors.ALARM_CHANGED, errors.NO_NEXT],
    annotations={
        "readOnlyHint": False,
        "destructiveHint": True,
        "idempotentHint": False,
        "openWorldHint": False,
    },
    description="Skip the next occurrence only. A one-time alarm becomes inactive.",
)
async def skip_next(
    alarm_id: AlarmId,
    service: Inject[AlarmService],
    expected_revision: _Revision = None,
) -> AlarmResponse:
    skipped = await service.skip_next(alarm_id, expected_revision=expected_revision)
    return to_response(skipped)


@router.post(
    "/{alarm_id}/undo-skip",
    raises=[errors.ALARM_MISSING, errors.ALARM_CHANGED, errors.NO_SKIP],
    dependencies=[bearer],
)
@mcp.tool(
    raises=[errors.ALARM_MISSING, errors.ALARM_CHANGED, errors.NO_SKIP],
    annotations={
        "readOnlyHint": False,
        "destructiveHint": True,
        "idempotentHint": True,
        "openWorldHint": False,
    },
    description="Restore the last skipped wake time if it is still in the future.",
)
async def undo_skip(
    alarm_id: AlarmId,
    service: Inject[AlarmService],
    expected_revision: _Revision = None,
) -> AlarmResponse:
    restored = await service.undo_skip(alarm_id, expected_revision=expected_revision)
    return to_response(restored)
