from fastapi_canon import Router

from huerise.presentation.schema import Schema


class Health(Schema):
    status: str = "ok"


router = Router(namespace="system", tags=["system"])


@router.get("/health")
async def health_check() -> Health:
    return Health()
