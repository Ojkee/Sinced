from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Protocol

from dateutil.relativedelta import relativedelta

from sinced.common import TimeProvider, utc_now
from sinced.record.field_category import FieldCategory
from sinced.record.field_date import FieldDate
from sinced.record.field_status import FieldStatus, RecordStatus
from sinced.record.record_error import ParsingFlagError, RecordSyntaxError
from sinced.record.util import (
    field_of_string,
    make_delta,
    relativedelta_of_string,
    string_of_delta,
)


class SupportStr(Protocol):
    def __str__(self) -> str: ...


def _parse_status_field(raw: str) -> RecordStatus | None:
    parsed = FieldStatus().parse(raw)
    return parsed.status if parsed is not None else None


@dataclass
class Record:
    title: str
    date_created: datetime = field(default_factory=utc_now)
    category: FieldCategory | None = field(default=None)
    user_date: FieldDate | None = field(default=None)
    recurring_delta: relativedelta | None = field(default=None)
    status: FieldStatus = field(default_factory=FieldStatus)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Record:
        ctors: list[Callable[[str], Any]] = [
            datetime.fromisoformat,
            relativedelta_of_string,
            lambda raw: FieldStatus().parse(raw),
        ]
        parsed: dict[str, Any] = {}
        for key, value in data.items():
            if value == "None":
                parsed[key] = None
                continue
            parsed[key] = value
            for ctor in ctors:
                field = field_of_string(value, ctor)
                if field is not None:
                    parsed[key] = field
                    break

        category = parsed.get("category")
        if isinstance(category, str):
            parsed["category"] = FieldCategory(category.lstrip("@"))
        user_date = parsed.get("user_date")
        if isinstance(user_date, datetime):
            parsed["user_date"] = FieldDate(user_date)

        return cls(**parsed)

    def to_dict(self) -> dict[str, SupportStr]:
        parsed: dict[str, SupportStr] = {}
        for key, value in self.__dict__.items():
            if isinstance(value, datetime):
                parsed[key] = value.isoformat()
            elif isinstance(value, relativedelta):
                parsed[key] = string_of_delta(value)
            elif isinstance(value, FieldCategory):
                parsed[key] = value.name if value.name is not None else "None"
            elif isinstance(value, FieldDate):
                parsed[key] = (
                    value.date.isoformat() if value.date is not None else "None"
                )
            elif isinstance(value, FieldStatus):
                parsed[key] = value.status.value
            elif isinstance(value, RecordStatus):
                parsed[key] = value.value
            else:
                parsed[key] = str(value)

        return parsed

    def __str__(self) -> str:
        category = (
            f" {self.category}"
            if self.category is not None and self.category.name is not None
            else ""
        )
        date = (
            self.user_date.date.strftime(" - %d/%m/%Y")
            if self.user_date is not None and self.user_date.date is not None
            else ""
        )
        return f"{self.title}{category}{date}"

    def __repr__(self) -> str:
        return str(self.to_dict())

    @classmethod
    def of_params(
        cls,
        *record_data: str,
        time_now: TimeProvider | None = None,
    ) -> Record:
        date_created = time_now() if time_now is not None else utc_now()
        match record_data:
            case (title,) if not title.startswith("-"):
                return Record(title, date_created=date_created)
            case (title, user_date_str):
                user_date = FieldDate(time_now=time_now).parse(user_date_str)
                return Record(title, date_created=date_created, user_date=user_date)
            case (title, user_date_str, flag) if flag.startswith("-"):
                delta = make_delta(flag[1:])
                user_date = FieldDate(time_now=time_now).parse(user_date_str)
                return Record(
                    title,
                    date_created=date_created,
                    user_date=user_date,
                    recurring_delta=delta,
                )
            case (title, user_date_str, flag, flag_param) if flag.startswith("-"):
                try:
                    n = int(flag_param)
                except ValueError:
                    raise ParsingFlagError(flag_param) from None
                if n <= 0:
                    raise ParsingFlagError(flag_param)
                delta = make_delta(flag[1:], n)
                user_date = FieldDate(time_now=time_now).parse(user_date_str)
                return Record(
                    title,
                    date_created=date_created,
                    user_date=user_date,
                    recurring_delta=delta,
                )
            case _:
                raise RecordSyntaxError()

    def next_appearance(
        self,
        time_now: TimeProvider | None = None,
    ) -> Record:
        user_date = self.user_date.date if self.user_date is not None else None
        if (
            not self.recurring_delta
            or user_date is None
            or (user_date + self.recurring_delta <= user_date)
        ):
            return self

        anchor = user_date
        now = time_now() if time_now is not None else utc_now()

        new_date = anchor
        step = 1
        while new_date < now:
            new_date = anchor + self.recurring_delta * step
            step += 1

        return Record(
            title=self.title,
            date_created=self.date_created,
            category=self.category,
            user_date=FieldDate(new_date),
            recurring_delta=self.recurring_delta,
            status=self._next_status(new_date),
        )

    def _next_status(self, new_date: datetime) -> FieldStatus:
        user_date = self.user_date.date if self.user_date is not None else None
        if self.status.status is not RecordStatus.DONE or user_date is None:
            return self.status

        return (
            FieldStatus(RecordStatus.ONGOING) if new_date > user_date else self.status
        )
