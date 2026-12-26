from uuid import UUID

from fastapi_canon import CanonResponse, Inject, Router

from huerise.features.alarms.application.service import AlarmService
from huerise.features.alarms.domain.repository import AlarmRepository
from huerise.features.alarms.domain.schedule import Schedule
from huerise.features.alarms.presentation.errors import (
    ALARM_MISSING,
    CREATE_ERRORS,
    SKIP_ERRORS,
    UPDATE_ERRORS,
)
from huerise.features.alarms.presentation.mapper import to_changes, to_response
from huerise.features.alarms.presentation.schema import (
    AlarmResponse,
    CreateAlarm,
    UpdateAlarm,
)
from huerise.platform.auth import bearer, signed_in

router = Router(
    namespace="huerise",
    prefix="/alarms",
    tags=["alarms"],
    requires=signed_in,
)


@router.get("", dependencies=[bearer])
@router.mcp.tool(
    annotations={"readOnlyHint": True, "openWorldHint": False},
    description="List alarms with their IDs, upcoming start and wake times, and last outcome.",
)
async def list_alarms(alarms: Inject[AlarmRepository]) -> list[AlarmResponse]:
    return [to_response(alarm) for alarm in await alarms.list_alarms()]


@router.post("", status_code=201, raises=CREATE_ERRORS, dependencies=[bearer])
@router.mcp.tool(
    raises=CREATE_ERRORS,
    annotations={
        "readOnlyHint": False,
        "destructiveHint": False,
        "idempotentHint": False,
        "openWorldHint": False,
    },
    description="Schedule a sunrise to finish at wakeTime. Choose onDate once or weekdays weekly, and a profile or scene.",
)
async def create_alarm(
    alarm: CreateAlarm, service: Inject[AlarmService]
) -> AlarmResponse:
    schedule = Schedule(alarm.wake_time, alarm.timezone, alarm.on_date, alarm.weekdays)
    created = await service.create(
        schedule,
        profile=alarm.profile,
        scene=alarm.scene,
        duration_seconds=alarm.duration_seconds,
        enabled=alarm.enabled,
    )
    return to_response(created)


@router.patch("/{alarm_id}", raises=UPDATE_ERRORS, dependencies=[bearer])
@router.mcp.tool(
    raises=UPDATE_ERRORS,
    annotations={
        "readOnlyHint": False,
        "destructiveHint": True,
        "openWorldHint": False,
    },
    description="Edit only the supplied fields. Setting weekdays replaces onDate and vice versa. Use enabled to pause or resume.",
)
async def update_alarm(
    alarm_id: UUID, changes: UpdateAlarm, service: Inject[AlarmService]
) -> AlarmResponse:
    return to_response(await service.update(alarm_id, to_changes(changes)))


@router.delete(
    "/{alarm_id}",
    response=CanonResponse.empty(),
    raises=[ALARM_MISSING],
    dependencies=[bearer],
)
@router.mcp.tool(
    raises=[ALARM_MISSING],
    annotations={
        "readOnlyHint": False,
        "destructiveHint": True,
        "idempotentHint": True,
        "openWorldHint": False,
    },
    description="Permanently remove an alarm. This leaves an already running sunrise alone.",
)
async def delete_alarm(alarm_id: UUID, service: Inject[AlarmService]) -> None:
    await service.delete(alarm_id)


@router.post("/{alarm_id}/skip-next", raises=SKIP_ERRORS, dependencies=[bearer])
@router.mcp.tool(
    raises=SKIP_ERRORS,
    annotations={
        "readOnlyHint": False,
        "destructiveHint": True,
        "idempotentHint": False,
        "openWorldHint": False,
    },
    description="Skip the next occurrence only. A one-time alarm becomes inactive.",
)
async def skip_next(alarm_id: UUID, service: Inject[AlarmService]) -> AlarmResponse:
    return to_response(await service.skip_next(alarm_id))
