from fastapi_canon import Inject, Router

from huerise.features.alarms.application import RunControl
from huerise.features.sunrise.application import ResolveSunrise
from huerise.features.sunrise.presentation import (
    SunriseRequest,
    errors as sunrise_errors,
)
from huerise.presentation import bearer, signed_in

from . import errors
from .schema import StartedResponse

router = Router(
    namespace="huerise",
    tags=["sunrise"],
    requires=signed_in,
    raises=[
        sunrise_errors.PROFILES_INVALID,
        sunrise_errors.PROFILE_MISSING,
        sunrise_errors.INVALID_SUNRISE,
        sunrise_errors.NO_BRIDGE,
        sunrise_errors.BRIDGE_UNAVAILABLE,
        sunrise_errors.SCENE_MISSING,
        sunrise_errors.SCENE_AMBIGUOUS,
        sunrise_errors.INTERRUPTED,
        errors.RUN_CHANGED,
    ],
)


@router.post("/sunrises", dependencies=[bearer])
@router.mcp.tool(
    annotations={
        "readOnlyHint": False,
        "destructiveHint": True,
        "idempotentHint": False,
        "openWorldHint": False,
    },
    description="Start now. Pass an empty sunrise for the default profile.",
)
async def start(
    sunrise: SunriseRequest,
    plans: Inject[ResolveSunrise],
    control: Inject[RunControl],
) -> StartedResponse:
    plan = await plans(
        profile=sunrise.profile,
        scene=sunrise.scene,
        duration_seconds=sunrise.duration_seconds,
    )
    result = await control.start(plan)
    return StartedResponse(
        profile=plan.profile,
        scene=plan.scene,
        duration_seconds=plan.duration_seconds,
        ends_at=result.wake_at,
        run_id=result.id,
    )
