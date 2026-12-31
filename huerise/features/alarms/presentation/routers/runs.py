from typing import Annotated

from fastapi import Query
from fastapi_canon import Inject, Router
from mcp.types import ToolAnnotations

from huerise.features.alarms.application import RunControl
from huerise.features.alarms.domain import AlarmId, RunId, RunRepository
from huerise.features.alarms.presentation import errors
from huerise.features.alarms.presentation.mapper import run_response
from huerise.features.alarms.presentation.schemas import CancelRun, RunResponse, Snooze
from huerise.features.sunrise.domain import StopMode
from huerise.presentation import signed_in

router = Router(
    namespace="huerise",
    prefix="/api/v1/alarm-runs",
    tags=["alarm runs"],
    requires=signed_in,
)
mcp = router.mcp


@router.get("")
@mcp.tool(
    annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False),
    description="List recent runs, optionally for a specific alarm.",
)
async def list_runs(
    runs: Inject[RunRepository],
    alarm_id: Annotated[AlarmId | None, Query(alias="alarmId")] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> list[RunResponse]:
    history = await runs.history(alarm_id=alarm_id, limit=limit)
    return [run_response(run) for run in history]


@router.get("/active")
@mcp.tool(
    annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False),
    description="Find active, retrying or snoozed runs and their run IDs.",
)
async def list_active_runs(runs: Inject[RunRepository]) -> list[RunResponse]:
    return [run_response(run) for run in await runs.active()]


@router.post(
    "/{run_id}/cancel",
    raises=[
        errors.RUN_MISSING,
        errors.RUN_CHANGED,
        errors.RUN_INACTIVE,
        errors.STOP_UNCONFIRMED,
    ],
)
@mcp.tool(
    raises=[
        errors.RUN_MISSING,
        errors.RUN_CHANGED,
        errors.RUN_INACTIVE,
        errors.STOP_UNCONFIRMED,
    ],
    annotations=ToolAnnotations(
        read_only_hint=False,
        destructive_hint=True,
        idempotent_hint=True,
        open_world_hint=False,
    ),
    description="Cancel this run only. Choose off (default), hold or finish.",
)
async def cancel_run(
    run_id: RunId, control: Inject[RunControl], options: CancelRun | None = None
) -> RunResponse:
    mode = options.mode if options else StopMode.OFF
    stopped = await control.cancel(run_id, mode)
    return run_response(stopped)


@router.post(
    "/{run_id}/snooze",
    status_code=201,
    raises=[
        errors.RUN_MISSING,
        errors.RUN_CHANGED,
        errors.RUN_INACTIVE,
        errors.STOP_UNCONFIRMED,
    ],
)
@mcp.tool(
    raises=[
        errors.RUN_MISSING,
        errors.RUN_CHANGED,
        errors.RUN_INACTIVE,
        errors.STOP_UNCONFIRMED,
    ],
    annotations=ToolAnnotations(
        read_only_hint=False,
        destructive_hint=True,
        idempotent_hint=False,
        open_world_hint=False,
    ),
    description="Turn off this sunrise and schedule a short fade for later.",
)
async def snooze(
    run_id: RunId, control: Inject[RunControl], options: Snooze
) -> RunResponse:
    child = await control.snooze(run_id, options.minutes)
    return run_response(child)
