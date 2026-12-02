from uuid import UUID

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import Depends, status
from fastapi_canon import APIRouter, CanonResponse

from huerise.features.daylight_alarm.application import (
    DaylightAlarm,
    DaylightAlarmConfiguration,
)
from huerise.features.daylight_alarm.presentation.errors import (
    RUN_NOT_FOUND,
    configuration_errors,
    start_alarm_errors,
)
from huerise.features.daylight_alarm.presentation.mappers import (
    to_configuration_response,
)
from huerise.features.daylight_alarm.presentation.schemas import (
    AlarmStatusResponse,
    DaylightAlarmConfigurationRequest,
    DaylightAlarmConfigurationResponse,
    ProfileInput,
    ProfileRevision,
    RunResponse,
    StartRequest,
)
from huerise.platform.api.authentication import require_api_key
from huerise.platform.api.errors import AUTHENTICATION_REQUIRED

router = APIRouter(
    prefix="/daylight-alarm",
    tags=["daylight-alarm"],
    route_class=DishkaRoute,
    raises=[AUTHENTICATION_REQUIRED],
    dependencies=[Depends(require_api_key)],
)


@router.get(
    "/configuration",
    status_code=200,
    response_model=DaylightAlarmConfigurationResponse,
    operation_id="getDaylightAlarmConfiguration",
    raises=configuration_errors,
)
async def get_configuration(
    configuration: FromDishka[DaylightAlarmConfiguration],
) -> DaylightAlarmConfigurationResponse:
    alarm_configuration = await configuration.get()
    return to_configuration_response(alarm_configuration)


@router.put(
    "/configuration",
    status_code=200,
    response_model=DaylightAlarmConfigurationResponse,
    operation_id="setDaylightAlarmConfiguration",
    raises=configuration_errors,
)
async def set_configuration(
    body: DaylightAlarmConfigurationRequest,
    configuration: FromDishka[DaylightAlarmConfiguration],
) -> DaylightAlarmConfigurationResponse:
    after_alarm = body.after_alarm
    alarm_configuration = await configuration.save(
        room_id=body.room_id,
        scene_id=body.scene_id,
        duration_seconds=body.duration_seconds,
        after_alarm_room_id=after_alarm.room_id if after_alarm is not None else None,
        after_alarm_scene_id=after_alarm.scene_id if after_alarm is not None else None,
        after_alarm_delay_seconds=(
            after_alarm.delay_seconds if after_alarm is not None else None
        ),
    )
    return to_configuration_response(alarm_configuration)


@router.post(
    "/start",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=AlarmStatusResponse,
    operation_id="startDaylightAlarm",
    raises=start_alarm_errors,
)
async def start(
    alarm: FromDishka[DaylightAlarm],
    body: StartRequest | None = None,
) -> AlarmStatusResponse:
    request = body or StartRequest()
    run = await alarm.start(
        profile=request.profile,
        duration_seconds=request.duration_seconds,
        request_id=request.request_id,
    )
    return AlarmStatusResponse(run_id=run.run_id, duration_seconds=run.duration_seconds)


@router.get("/runs/{run_id}", operation_id="getAlarmRun", raises=[RUN_NOT_FOUND])
async def get_run(run_id: UUID, alarm: FromDishka[DaylightAlarm]) -> RunResponse:
    run = alarm.get_run(run_id)
    return RunResponse(
        run_id=run.run_id, duration_seconds=run.duration_seconds, state=run.state
    )


@router.post(
    "/configuration/validate",
    operation_id="validateProfiles",
    raises=configuration_errors,
)
async def validate_profiles(
    body: ProfileInput, configuration: FromDishka[DaylightAlarmConfiguration]
) -> ProfileRevision:
    return ProfileRevision(
        revision=await configuration.check_profiles(body.contents, apply=False)
    )


@router.put("/profiles", operation_id="applyProfiles", raises=configuration_errors)
async def apply_profiles(
    body: ProfileInput, configuration: FromDishka[DaylightAlarmConfiguration]
) -> ProfileRevision:
    return ProfileRevision(
        revision=await configuration.check_profiles(body.contents, apply=True)
    )


@router.post(
    "/stop",
    response=CanonResponse.empty(),
    response_model=None,
    operation_id="stopDaylightAlarm",
)
async def stop(alarm: FromDishka[DaylightAlarm]) -> None:
    await alarm.stop()
