from fastapi_canon import Inject, Router

from huerise.features.alarms.application import RunControl
from huerise.features.sunrise.application import ResolveSunrise
from huerise.features.sunrise.presentation import (
    StartedResponse,
    SunriseRequest,
)
from huerise.presentation import bearer, signed_in

from .errors import START_RUN_ERRORS

router = Router(namespace="huerise", tags=["sunrise"], requires=signed_in)
mcp = router.mcp


@router.post("/sunrises", raises=START_RUN_ERRORS, dependencies=[bearer])
@mcp.tool(
    raises=START_RUN_ERRORS,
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
