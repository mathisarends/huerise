from fastapi_canon import Inject, Router
from mcp.types import ToolAnnotations

from huerise.features.alarms.application import CheckReadiness
from huerise.features.alarms.presentation.schemas import StatusResponse
from huerise.presentation import signed_in

router = Router(
    namespace="huerise", prefix="/api/v1", tags=["system"], requires=signed_in
)
mcp = router.mcp


@router.get("/status")
@mcp.tool(
    annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False),
    description="Check the scheduler, SQLite and Hue Bridge without changing lights.",
)
async def get_status(check: Inject[CheckReadiness]) -> StatusResponse:
    status = await check()
    return StatusResponse.model_validate(status)
