from fastapi_canon import Router

from .schema import Health

router = Router(namespace="system", tags=["system"])


@router.get("/health")
async def health_check() -> Health:
    return Health()
