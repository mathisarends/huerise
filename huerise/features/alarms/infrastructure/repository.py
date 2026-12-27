from datetime import UTC, date, datetime, time, timedelta
from typing import TypedDict
from uuid import UUID

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from huerise.features.alarms.domain import (
    Alarm,
    InvalidSchedule,
    Outcome,
    Schedule,
    Weekday,
)
from huerise.features.sunrise.domain import InvalidSunrise, Sunrise

from .orm import AlarmRow


class SqlAlarmRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_alarms(self) -> list[Alarm]:
        query = select(AlarmRow).order_by(
            AlarmRow.next_start_utc.nulls_last(), AlarmRow.id
        )
        return [_to_alarm(row) for row in await self._session.scalars(query)]

    async def get_by_id(self, alarm_id: UUID) -> Alarm | None:
        row = await self._session.get(AlarmRow, alarm_id)
        return _to_alarm(row) if row else None

    async def due(self, now: datetime) -> Alarm | None:
        query = (
            select(AlarmRow)
            .where(AlarmRow.next_start_utc <= int(now.timestamp()))
            .order_by(AlarmRow.next_start_utc, AlarmRow.id)
            .limit(1)
        )
        row = await self._session.scalar(query)
        return _to_alarm(row) if row else None

    async def add(self, alarm: Alarm) -> None:
        self._session.add(AlarmRow(id=alarm.id, **_values(alarm)))
        await self._session.flush()

    async def save(self, alarm: Alarm) -> bool:
        query = (
            update(AlarmRow)
            .where(AlarmRow.id == alarm.id, AlarmRow.revision == alarm.revision - 1)
            .values(**_values(alarm))
            .returning(AlarmRow.id)
        )
        return await self._session.scalar(query) is not None

    async def finish(self, alarm_id: UUID, wake_at: datetime, result: Outcome) -> None:
        await self._session.execute(
            update(AlarmRow)
            .where(
                AlarmRow.id == alarm_id,
                AlarmRow.last_wake_utc == _seconds(wake_at),
                AlarmRow.last_result == Outcome.CLAIMED,
            )
            .values(last_result=result, revision=AlarmRow.revision + 1)
        )

    async def delete(self, alarm_id: UUID) -> bool:
        query = delete(AlarmRow).where(AlarmRow.id == alarm_id).returning(AlarmRow.id)
        return await self._session.scalar(query) is not None


def _to_alarm(row: AlarmRow) -> Alarm:
    start = _utc(row.next_start_utc)
    try:
        schedule = Schedule(
            row.wake_time,
            row.timezone,
            row.on_date,
            tuple(Weekday(day) for day in row.weekdays),
        )
        sunrise = Sunrise(row.profile, row.scene, row.duration_seconds)
    except (InvalidSchedule, InvalidSunrise, ValueError) as error:
        raise RuntimeError(f"Invalid stored alarm {row.id}") from error
    return Alarm(
        id=row.id,
        schedule=schedule,
        sunrise=sunrise,
        next_wake_at=start + timedelta(seconds=row.duration_seconds) if start else None,
        last_wake_at=_utc(row.last_wake_utc),
        last_result=Outcome(row.last_result) if row.last_result else None,
        revision=row.revision,
    )


def _utc(seconds: int | None) -> datetime | None:
    return datetime.fromtimestamp(seconds, UTC) if seconds is not None else None


class _AlarmFields(TypedDict):
    wake_time: time
    timezone: str
    on_date: date | None
    weekdays: list[str]
    profile: str | None
    scene: str
    duration_seconds: int
    next_start_utc: int | None
    last_wake_utc: int | None
    last_result: Outcome | None
    revision: int


def _values(alarm: Alarm) -> _AlarmFields:
    return {
        "wake_time": alarm.schedule.wake_time,
        "timezone": alarm.schedule.timezone,
        "on_date": alarm.schedule.on_date,
        "weekdays": list(alarm.schedule.weekdays),
        "profile": alarm.sunrise.profile,
        "scene": alarm.sunrise.scene,
        "duration_seconds": alarm.sunrise.duration_seconds,
        "next_start_utc": _seconds(alarm.next_start_at),
        "last_wake_utc": _seconds(alarm.last_wake_at),
        "last_result": alarm.last_result,
        "revision": alarm.revision,
    }


def _seconds(value: datetime | None) -> int | None:
    return int(value.timestamp()) if value is not None else None
