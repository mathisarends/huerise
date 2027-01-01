from fastapi import Response
from fastapi_canon import Inject, Router

from huerise.features.alarms.application import CheckReadiness

from .schemas import Health

router = Router(namespace="system", tags=["system"])


@router.get("/health")
async def health_check() -> Health:
    return Health()


@router.get("/ready")
async def ready(response: Response, check: Inject[CheckReadiness]) -> Health:
    status = await check()
    if not status.ready:
        response.status_code = 503
        return Health(status="unavailable")
    return Health()
