from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import Depends
from fastapi_canon import APIRouter

from huerise.features.health.application import Doctor
from huerise.features.health.presentation.errors import doctor_errors
from huerise.features.health.presentation.mappers import to_doctor_response
from huerise.features.health.presentation.schemas import DoctorResponse
from huerise.platform.api.authentication import require_api_key
from huerise.platform.api.errors import AUTHENTICATION_REQUIRED

doctor_router = APIRouter(
    tags=["health"],
    route_class=DishkaRoute,
    raises=[AUTHENTICATION_REQUIRED],
    dependencies=[Depends(require_api_key)],
)


@doctor_router.get(
    "/doctor",
    status_code=200,
    response_model=DoctorResponse,
    operation_id="doctor",
    raises=doctor_errors,
)
async def doctor(
    doctor: FromDishka[Doctor],
) -> DoctorResponse:
    report = await doctor.check()
    return to_doctor_response(report)
