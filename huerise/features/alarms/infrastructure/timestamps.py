from datetime import UTC, datetime


def utc(value: int | None) -> datetime | None:
    return datetime.fromtimestamp(value, UTC) if value is not None else None


def seconds(value: datetime | None) -> int | None:
    return int(value.timestamp()) if value is not None else None
