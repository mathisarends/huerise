from fastapi_canon import Inject, Router
from mcp.types import ToolAnnotations

from huerise.features.alarms.application import RunControl
from huerise.features.alarms.presentation import errors
from huerise.features.alarms.presentation.schemas import StartedResponse
from huerise.features.sunrise.application import ResolveSunrise
from huerise.features.sunrise.presentation import SunriseRequest
from huerise.presentation import signed_in

router = Router(
    namespace="huerise",
    prefix="/api/v1",
    tags=["sunrise"],
    requires=signed_in,
    raises=[
        errors.PROFILES_INVALID,
        errors.PROFILE_MISSING,
        errors.INVALID_SUNRISE,
        errors.NO_BRIDGE,
        errors.BRIDGE_UNAVAILABLE,
        errors.SCENE_MISSING,
        errors.SCENE_AMBIGUOUS,
        errors.INTERRUPTED,
        errors.RUN_CHANGED,
    ],
)
mcp = router.mcp


@router.post("/sunrises")
@mcp.tool(
    annotations=ToolAnnotations(
        read_only_hint=False,
        destructive_hint=True,
        idempotent_hint=False,
        open_world_hint=False,
    ),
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
