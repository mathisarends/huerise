from huerise.features.alarms.application.service import Changes
from huerise.features.alarms.domain.alarm import Alarm
from huerise.features.alarms.presentation.schema import AlarmResponse, UpdateAlarm


def to_changes(request: UpdateAlarm) -> Changes:
    return Changes(
        wake_time=request.wake_time,
        timezone=request.timezone,
        on_date=request.on_date,
        weekdays=request.weekdays,
        profile=request.profile,
        scene=request.scene,
        duration_seconds=request.duration_seconds,
        enabled=request.enabled,
    )


def to_response(alarm: Alarm) -> AlarmResponse:
    return AlarmResponse(
        id=alarm.id,
        wake_time=alarm.schedule.wake_time,
        timezone=alarm.schedule.timezone,
        on_date=alarm.schedule.on_date,
        weekdays=alarm.schedule.weekdays,
        profile=alarm.sunrise.profile,
        scene=alarm.sunrise.scene,
        duration_seconds=alarm.sunrise.duration_seconds,
        enabled=alarm.enabled,
        next_start_at=alarm.next_start_at,
        next_wake_at=alarm.next_wake_at,
        last_wake_at=alarm.last_wake_at,
        last_result=alarm.last_result,
    )
