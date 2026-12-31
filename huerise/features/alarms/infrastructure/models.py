from datetime import date, time
from typing import ClassVar

from sqlalchemy import JSON, Uuid
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from huerise.features.alarms.domain import AlarmId, RunId


class Base(DeclarativeBase):
    type_annotation_map: ClassVar = {AlarmId: Uuid(), RunId: Uuid()}


class AlarmRow(Base):
    __tablename__ = "alarms"

    id: Mapped[AlarmId] = mapped_column(primary_key=True)
    name: Mapped[str | None]
    wake_time: Mapped[time]
    timezone: Mapped[str]
    on_date: Mapped[date | None]
    weekdays: Mapped[list[str]] = mapped_column(JSON)
    profile: Mapped[str | None]
    scene: Mapped[str]
    duration_seconds: Mapped[int]
    next_start_utc: Mapped[int | None] = mapped_column(index=True)
    last_wake_utc: Mapped[int | None]
    last_result: Mapped[str | None]
    revision: Mapped[int]


class RunRow(Base):
    __tablename__ = "alarm_runs"

    id: Mapped[RunId] = mapped_column(primary_key=True)
    alarm_id: Mapped[AlarmId | None] = mapped_column(index=True)
    alarm_name: Mapped[str | None]
    parent_id: Mapped[RunId | None]
    scheduled_utc: Mapped[int] = mapped_column(index=True)
    wake_utc: Mapped[int]
    profile: Mapped[str | None]
    scene: Mapped[str]
    duration_seconds: Mapped[int]
    status: Mapped[str]
    target: Mapped[str | None]
    attempts: Mapped[int]
    started_utc: Mapped[int | None]
    finished_utc: Mapped[int | None]
    updated_utc: Mapped[int]
    next_check_utc: Mapped[int | None] = mapped_column(index=True)
    last_error: Mapped[str | None]
    revision: Mapped[int]
