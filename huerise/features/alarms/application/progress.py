from dataclasses import replace
from datetime import datetime, timedelta

from huerise.features.alarms.domain import AlarmRun, Failure, RunStatus
from huerise.features.sunrise.domain import Observation

_BACKOFF_SECONDS = (2, 5, 10, 30)
_FINAL_START_MARGIN = timedelta(seconds=3)
_CHECK_INTERVAL = timedelta(seconds=15)
_VERIFY_GRACE = timedelta(seconds=10)
_LATE_GRACE = timedelta(seconds=5)
_WRITE_TIMEOUT = timedelta(seconds=15)


def reconcile(run: AlarmRun, now: datetime, observation: Observation) -> AlarmRun:
    run = replace(run, target=observation.target)
    if observation.changed:
        return run.finish(RunStatus.INTERRUPTED, now, Failure.OVERRIDDEN)
    if not observation.available:
        return retry(run, now, Failure.UNREACHABLE)
    if run.status == RunStatus.FADING and not observation.dim:
        run = running(run, now)
    if run.status == RunStatus.RUNNING:
        return _verify(run, now, observation)
    if not observation.dim:
        return run.finish(RunStatus.INTERRUPTED, now, Failure.OVERRIDDEN)
    if now > run.wake_at + _LATE_GRACE:
        return run.finish(RunStatus.FAILED, now, Failure.UNCONFIRMED)
    return writing(run, now, RunStatus.FADING)


def retry(run: AlarmRun, now: datetime, error: Failure) -> AlarmRun:
    deadline = run.wake_at
    if run.status == RunStatus.RUNNING:
        deadline += _VERIFY_GRACE
    if now >= deadline:
        return run.finish(RunStatus.FAILED, now, error)
    last_start = run.wake_at - _FINAL_START_MARGIN
    if run.status == RunStatus.PENDING and now < last_start:
        deadline = last_start
    index = min(max(run.attempts - 1, 0), len(_BACKOFF_SECONDS) - 1)
    delay = timedelta(seconds=_BACKOFF_SECONDS[index])
    return replace(run, last_error=error, next_check_at=min(now + delay, deadline))


def writing(run: AlarmRun, now: datetime, status: RunStatus) -> AlarmRun:
    return replace(
        run,
        status=status,
        last_error=None,
        updated_at=now,
        next_check_at=min(now + _WRITE_TIMEOUT, run.wake_at),
    )


def running(run: AlarmRun, now: datetime) -> AlarmRun:
    return replace(
        run,
        status=RunStatus.RUNNING,
        last_error=None,
        started_at=run.started_at or now,
        next_check_at=min(now + _CHECK_INTERVAL, run.wake_at),
    )


def _verify(run: AlarmRun, now: datetime, observation: Observation) -> AlarmRun:
    if now < run.wake_at:
        current = running(run, now)
        if observation.partial:
            return replace(current, last_error=Failure.UNREACHABLE)
        return current
    if observation.reached:
        return run.finish(RunStatus.COMPLETED, now)
    error = Failure.UNREACHABLE if observation.partial else Failure.UNCONFIRMED
    return retry(run, now, error)
