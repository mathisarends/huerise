from fastapi_canon import Inject, Router
from mcp.types import ToolAnnotations

from huerise.features.sunrise.application import (
    Bridge,
    Profiles,
)
from huerise.presentation import signed_in

from . import errors
from .schemas import (
    ProfileResponse,
    SceneResponse,
)

router = Router(
    namespace="huerise", prefix="/api/v1", tags=["sunrise"], requires=signed_in
)
mcp = router.mcp


@router.get("/profiles", raises=[errors.PROFILES_INVALID])
@mcp.tool(
    raises=[errors.PROFILES_INVALID],
    annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False),
    description="List named sunrise profiles and the default profile.",
)
async def list_profiles(profiles: Inject[Profiles]) -> list[ProfileResponse]:
    return [ProfileResponse.model_validate(p) for p in await profiles()]


@router.get(
    "/scenes",
    raises=[errors.NO_BRIDGE, errors.BRIDGE_UNAVAILABLE],
)
@mcp.tool(
    raises=[errors.NO_BRIDGE, errors.BRIDGE_UNAVAILABLE],
    annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False),
    description="Find Hue scenes by room or zone and get their unique IDs.",
)
async def list_scenes(bridge: Inject[Bridge]) -> list[SceneResponse]:
    return [SceneResponse.model_validate(s) for s in await bridge.list_scenes()]
