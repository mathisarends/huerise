from dataclasses import replace
from datetime import UTC, datetime

from pydantic import BaseModel, TypeAdapter
from sqlalchemy import insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from huerise.features.alarms.domain import (
    AlarmId,
    AlarmRun,
    Failure,
    Outcome,
    RunChanged,
    RunId,
    RunStatus,
)
from huerise.features.sunrise.domain import InvalidSunrise, Sunrise, Target

from .models import AlarmRow, RunRow
from .timestamps import seconds, utc

_TARGET_ADAPTER = TypeAdapter(Target)
_OUTCOMES = {
    RunStatus.RUNNING: Outcome.STARTED,
    RunStatus.FAILED: Outcome.FAILED,
    RunStatus.MISSED: Outcome.MISSED,
    RunStatus.INTERRUPTED: Outcome.INTERRUPTED,
    RunStatus.CANCELLED: Outcome.CANCELLED,
    RunStatus.SNOOZED: Outcome.SNOOZED,
}


class _Progress(BaseModel):
    status: RunStatus
    target: str | None
    attempts: int
    started_utc: int | None
    finished_utc: int | None
    updated_utc: int
    next_check_utc: int | None
    last_error: Failure | None
    revision: int


class SqlRuns:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, run: AlarmRun) -> None:
        await self._session.execute(
            insert(RunRow).values(
                id=run.id,
                alarm_id=run.alarm_id,
                alarm_name=run.alarm_name,
                parent_id=run.parent_id,
                scheduled_utc=seconds(run.scheduled_at),
                wake_utc=seconds(run.wake_at),
                scene=run.sunrise.scene,
                profile=run.sunrise.profile,
                duration_seconds=run.sunrise.duration_seconds,
                **_progress(run).model_dump(),
            )
        )

    async def get(self, run_id: RunId) -> AlarmRun | None:
        row = await self._session.get(RunRow, run_id)
        return _to_run(row) if row else None

    async def due(self, now: datetime) -> RunId | None:
        query = (
            select(RunRow.id)
            .where(RunRow.next_check_utc <= int(now.timestamp()))
            .order_by(RunRow.next_check_utc, RunRow.wake_utc, RunRow.id)
            .limit(1)
        )
        return await self._session.scalar(query)

    async def active(self) -> list[AlarmRun]:
        query = (
            select(RunRow)
            .where(RunRow.next_check_utc.is_not(None))
            .order_by(RunRow.scheduled_utc, RunRow.id)
        )
        return [_to_run(row) for row in await self._session.scalars(query)]

    async def restore_skip(
        self, alarm_id: AlarmId, wake_at: datetime, now: datetime
    ) -> None:
        await self._session.execute(
            update(RunRow)
            .where(
                RunRow.alarm_id == alarm_id,
                RunRow.wake_utc == seconds(wake_at),
                RunRow.status == RunStatus.SKIPPED,
            )
            .values(
                status=RunStatus.RESTORED,
                updated_utc=seconds(now),
                finished_utc=seconds(now),
                revision=RunRow.revision + 1,
            )
        )

    async def history(self, *, alarm_id: AlarmId | None, limit: int) -> list[AlarmRun]:
        query = select(RunRow).order_by(RunRow.scheduled_utc.desc(), RunRow.id)
        if alarm_id is not None:
            query = query.where(RunRow.alarm_id == alarm_id)
        return [_to_run(row) for row in await self._session.scalars(query.limit(limit))]

    async def save(self, run: AlarmRun) -> AlarmRun:
        saved = replace(run, revision=run.revision + 1)
        query = (
            update(RunRow)
            .where(RunRow.id == run.id, RunRow.revision == run.revision)
            .values(**_progress(saved).model_dump())
            .returning(RunRow.id)
        )
        if await self._session.scalar(query) is None:
            raise RunChanged
        result = _OUTCOMES.get(run.status)
        if run.alarm_id and result and run.parent_id is None:
            await self._session.execute(
                update(AlarmRow)
                .where(
                    AlarmRow.id == run.alarm_id,
                    AlarmRow.last_wake_utc == seconds(run.wake_at),
                    AlarmRow.last_result == Outcome.CLAIMED,
                )
                .values(last_result=result, revision=AlarmRow.revision + 1)
            )
        return saved


def _progress(run: AlarmRun) -> _Progress:
    return _Progress(
        status=run.status,
        target=_TARGET_ADAPTER.dump_json(run.target).decode() if run.target else None,
        attempts=run.attempts,
        started_utc=seconds(run.started_at),
        finished_utc=seconds(run.finished_at),
        updated_utc=int(run.updated_at.timestamp()),
        next_check_utc=seconds(run.next_check_at),
        last_error=run.last_error,
        revision=run.revision,
    )


def _to_run(row: RunRow) -> AlarmRun:
    try:
        sunrise = Sunrise(row.profile, row.scene, row.duration_seconds)
    except InvalidSunrise as error:
        raise RuntimeError(f"Invalid sunrise for run {row.id}") from error
    return AlarmRun(
        id=row.id,
        alarm_id=row.alarm_id,
        alarm_name=row.alarm_name,
        parent_id=row.parent_id,
        scheduled_at=datetime.fromtimestamp(row.scheduled_utc, UTC),
        wake_at=datetime.fromtimestamp(row.wake_utc, UTC),
        sunrise=sunrise,
        status=RunStatus(row.status),
        target=_TARGET_ADAPTER.validate_json(row.target) if row.target else None,
        attempts=row.attempts,
        started_at=utc(row.started_utc),
        finished_at=utc(row.finished_utc),
        updated_at=datetime.fromtimestamp(row.updated_utc, UTC),
        next_check_at=utc(row.next_check_utc),
        last_error=Failure(row.last_error) if row.last_error else None,
        revision=row.revision,
    )
