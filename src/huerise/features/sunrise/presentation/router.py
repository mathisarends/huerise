from fastapi_canon import Inject, Router

from huerise.features.sunrise.application.ports import Bridge, Profiles
from huerise.features.sunrise.application.service import StartSunrise, SunrisePlans
from huerise.features.sunrise.presentation.errors import (
    BRIDGE_ERRORS,
    PROFILES_INVALID,
    START_ERRORS,
)
from huerise.features.sunrise.presentation.schema import (
    ProfileResponse,
    SceneResponse,
    StartedResponse,
    SunriseRequest,
)
from huerise.platform.auth import bearer, signed_in

router = Router(namespace="huerise", tags=["sunrise"], requires=signed_in)


@router.get("/profiles", raises=[PROFILES_INVALID], dependencies=[bearer])
@router.mcp.tool(
    raises=[PROFILES_INVALID],
    annotations={"readOnlyHint": True, "openWorldHint": False},
    description="List named sunrise profiles and the default profile.",
)
async def list_profiles(profiles: Inject[Profiles]) -> list[ProfileResponse]:
    return [ProfileResponse.model_validate(p) for p in await profiles.list_profiles()]


@router.get("/scenes", raises=BRIDGE_ERRORS, dependencies=[bearer])
@router.mcp.tool(
    raises=BRIDGE_ERRORS,
    annotations={"readOnlyHint": True, "openWorldHint": False},
    description="Find Hue scenes by room or zone and get their unique IDs.",
)
async def list_scenes(bridge: Inject[Bridge]) -> list[SceneResponse]:
    return [SceneResponse.model_validate(s) for s in await bridge.list_scenes()]


@router.post("/sunrises", raises=START_ERRORS, dependencies=[bearer])
@router.mcp.tool(
    raises=START_ERRORS,
    annotations={
        "readOnlyHint": False,
        "destructiveHint": True,
        "idempotentHint": False,
        "openWorldHint": False,
    },
    description="Start a sunrise immediately. Pass an empty sunrise for the default profile.",
)
async def start(
    sunrise: SunriseRequest,
    plans: Inject[SunrisePlans],
    start_sunrise: Inject[StartSunrise],
) -> StartedResponse:
    plan = await plans.resolve(
        profile=sunrise.profile,
        scene=sunrise.scene,
        duration_seconds=sunrise.duration_seconds,
    )
    result = await start_sunrise(plan)
    return StartedResponse(
        profile=plan.profile,
        scene=plan.scene,
        duration_seconds=plan.duration_seconds,
        ends_at=result.ends_at,
    )
