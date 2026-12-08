import io
import sys
from collections.abc import Generator
from datetime import UTC, datetime

import pytest
from dateutil.relativedelta import relativedelta
from tinydb import TinyDB
from tinydb.storages import MemoryStorage

from sinced.database import DatabaseHandler
from sinced.record import Record


class TimeProviderStub:
    def __init__(self, value: datetime) -> None:
        self._value = value

    def __call__(self) -> datetime:
        return self._value

    def __add__(self, dt: relativedelta) -> datetime:
        return self._value + dt


FROZEN_NOW = datetime(2024, 6, 15, tzinfo=UTC)


@pytest.fixture
def time_stub() -> TimeProviderStub:
    return TimeProviderStub(FROZEN_NOW)


@pytest.fixture
def db_handler(time_stub: TimeProviderStub) -> Generator[DatabaseHandler]:
    db = TinyDB(storage=MemoryStorage)
    yield DatabaseHandler(db, time_now=time_stub)
    db.close()


@pytest.fixture
def feed_stdin():
    """Redirect stdin for commands that prompt via input(); restore afterwards."""
    old_stdin = sys.stdin

    def feed(text: str) -> None:
        sys.stdin = io.StringIO(text)

    yield feed
    sys.stdin = old_stdin


@pytest.fixture
def precision_to_day():
    def set_one(r: Record) -> Record:
        new_date = datetime(
            r.date_created.year,
            r.date_created.month,
            r.date_created.day,
            tzinfo=UTC,
        )
        r.date_created = new_date
        if r.user_date is not None:
            new_user_date = datetime(
                r.user_date.year,
                r.user_date.month,
                r.user_date.day,
                tzinfo=UTC,
            )
            r.user_date = new_user_date
        return r

    def setter(records: list[Record]) -> list[Record]:
        return [set_one(record) for record in records]

    return setter
