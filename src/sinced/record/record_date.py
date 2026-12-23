import contextlib
from datetime import UTC, datetime

from sinced.common import TimeProvider, utc_now


class RecordDate:
    _USER_FORMAT = "%d/%m/%Y"

    time_provider: TimeProvider = utc_now

    @classmethod
    def matches(cls, date: str, time_now: TimeProvider | None = None) -> bool:
        try:
            cls.parse(date, time_now)
        except ValueError:
            return False

        return True

    @classmethod
    def parse(
        cls,
        date: str,
        time_now: TimeProvider | None = None,
    ) -> datetime:
        with contextlib.suppress(ValueError):
            return datetime.strptime(date, cls._USER_FORMAT).replace(tzinfo=UTC)

        now = time_now() if time_now is not None else cls.time_provider()
        try:
            return cls._short_format(date, now)
        except ValueError:
            raise ValueError(
                f"Invalid date format: {date!r}. Wanted dd/mm/yyyy or dd/mm"
            ) from None

    @classmethod
    def _short_format(cls, date: str, now: datetime) -> datetime:
        for year in range(now.year, now.year + 9):
            try:
                parsed = datetime.strptime(f"{date}/{year}", cls._USER_FORMAT).replace(
                    tzinfo=UTC
                )
            except ValueError:
                continue
            if parsed.date() >= now.date():
                return parsed
        raise ValueError()
