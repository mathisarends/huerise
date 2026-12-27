from fastapi_canon import Inject, Router

from huerise.features.sunrise.application import (
    Bridge,
    Profiles,
)
from huerise.presentation import bearer, signed_in

from .errors import (
    BRIDGE_ERRORS,
    PROFILES_INVALID,
)
from .schema import (
    ProfileResponse,
    SceneResponse,
)

router = Router(namespace="huerise", tags=["sunrise"], requires=signed_in)
mcp = router.mcp


@router.get("/profiles", raises=[PROFILES_INVALID], dependencies=[bearer])
@mcp.tool(
    raises=[PROFILES_INVALID],
    annotations={"readOnlyHint": True, "openWorldHint": False},
    description="List named sunrise profiles and the default profile.",
)
async def list_profiles(profiles: Inject[Profiles]) -> list[ProfileResponse]:
    return [ProfileResponse.model_validate(p) for p in await profiles()]


@router.get("/scenes", raises=BRIDGE_ERRORS, dependencies=[bearer])
@mcp.tool(
    raises=BRIDGE_ERRORS,
    annotations={"readOnlyHint": True, "openWorldHint": False},
    description="Find Hue scenes by room or zone and get their unique IDs.",
)
async def list_scenes(bridge: Inject[Bridge]) -> list[SceneResponse]:
    return [SceneResponse.model_validate(s) for s in await bridge.list_scenes()]
