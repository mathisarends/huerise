from huerise.features.alarms.application import Changes
from huerise.features.alarms.domain import Alarm, AlarmRun

from .schemas import AlarmResponse, RunResponse, UpdateAlarm


def to_changes(request: UpdateAlarm) -> Changes:
    return Changes(
        name=request.name,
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
        revision=alarm.revision,
        name=alarm.name,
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
        skipped_wake_at=alarm.skipped_wake_at,
        last_wake_at=alarm.last_wake_at,
        last_result=alarm.last_result,
    )


def run_response(run: AlarmRun) -> RunResponse:
    return RunResponse(
        id=run.id,
        alarm_id=run.alarm_id,
        alarm_name=run.alarm_name,
        parent_id=run.parent_id,
        status=run.status,
        scene=run.sunrise.scene,
        profile=run.sunrise.profile,
        duration_seconds=run.sunrise.duration_seconds,
        scheduled_at=run.scheduled_at,
        wake_at=run.wake_at,
        started_at=run.started_at,
        finished_at=run.finished_at,
        updated_at=run.updated_at,
        next_check_at=run.next_check_at,
        attempts=run.attempts,
        last_error=run.last_error,
    )
