from datetime import UTC, datetime


class Clock:
    def __call__(self) -> datetime:
        return datetime.now(UTC)
