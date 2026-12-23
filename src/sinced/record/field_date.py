from __future__ import annotations

import contextlib
from datetime import UTC, datetime

from sinced.common import TimeProvider, utc_now
from sinced.record.record_error import RecordSyntaxError


class FieldDate:
    _USER_FORMAT = "%d/%m/%Y"

    def __init__(
        self,
        date: datetime | None = None,
        time_now: TimeProvider | None = None,
    ) -> None:
        self._time_now = time_now if time_now is not None else utc_now
        self._date = date

    @property
    def date(self) -> datetime | None:
        return self._date

    def matches(self, date: str) -> bool:
        try:
            self.parse(date)
        except (ValueError, RecordSyntaxError):
            return False

        return True

    def parse(self, raw: str) -> FieldDate:
        with contextlib.suppress(ValueError):
            date = datetime.strptime(raw, self._USER_FORMAT).replace(tzinfo=UTC)
            return FieldDate(date, self._time_now)

        try:
            date = self._short_format(raw)
        except ValueError:
            raise RecordSyntaxError(
                f"Invalid date format: {raw!r}. Wanted dd/mm/yyyy or dd/mm"
            ) from None

        return FieldDate(date, self._time_now)

    def _short_format(self, date: str) -> datetime:
        now = self._time_now()
        for year in range(now.year, now.year + 9):
            try:
                parsed = datetime.strptime(f"{date}/{year}", self._USER_FORMAT).replace(
                    tzinfo=UTC
                )
            except ValueError:
                continue
            if parsed.date() >= now.date():
                return parsed
        raise ValueError()

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, FieldDate):
            return NotImplemented
        return self._date == other._date

    def __str__(self) -> str:
        return str(self._date) if self._date is not None else "None"
