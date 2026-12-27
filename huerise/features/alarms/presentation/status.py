from fastapi_canon import Inject, Router

from huerise.features.alarms.application import CheckReadiness
from huerise.presentation import bearer, signed_in

from .schema import StatusResponse

router = Router(namespace="huerise", tags=["system"], requires=signed_in)
mcp = router.mcp


@router.get("/status", dependencies=[bearer])
@mcp.tool(
    annotations={"readOnlyHint": True, "openWorldHint": False},
    description="Check the scheduler, SQLite and Hue Bridge without changing lights.",
)
async def get_status(check: Inject[CheckReadiness]) -> StatusResponse:
    status = await check()
    return StatusResponse.model_validate(status)
