from sqlalchemy import false, func, select, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from huerise.features.alarms.application import StorageStatus
from huerise.features.alarms.domain import RunStatus

from .models import AlarmRow, RunRow
from .timestamps import utc


class CheckStorage:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def __call__(self) -> StorageStatus:
        try:
            await self._session.execute(
                update(AlarmRow).where(false()).values(revision=AlarmRow.revision)
            )
            upcoming = await self._session.scalar(
                select(func.min(AlarmRow.next_start_utc))
            )
            last_failure = await self._session.scalar(
                select(func.max(RunRow.finished_utc)).where(
                    RunRow.status.in_([RunStatus.FAILED, RunStatus.MISSED])
                )
            )
        except SQLAlchemyError:
            return StorageStatus(writable=False)
        return StorageStatus(
            writable=True,
            next_start_at=utc(upcoming),
            last_failure_at=utc(last_failure),
        )
