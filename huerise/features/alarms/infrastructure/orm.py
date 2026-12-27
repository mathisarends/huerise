from datetime import date, time
from uuid import UUID

from sqlalchemy import JSON
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class AlarmRow(Base):
    __tablename__ = "alarms"

    id: Mapped[UUID] = mapped_column(primary_key=True)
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
