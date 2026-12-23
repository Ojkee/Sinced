import io
import sys
from collections.abc import Generator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from dateutil.relativedelta import relativedelta
from tinydb import TinyDB
from tinydb.storages import MemoryStorage

import sinced.common
from sinced.commands.command_handler import CommandHandler
from sinced.common import Context
from sinced.database import DatabaseHandler
from sinced.record import FieldCategory, FieldDate, FieldStatus, Record, RecordStatus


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
        if r.user_date is not None and r.user_date.date is not None:
            user_date = r.user_date.date
            new_user_date = datetime(
                user_date.year,
                user_date.month,
                user_date.day,
                tzinfo=UTC,
            )
            r.user_date = FieldDate(new_user_date)
        return r

    def setter(records: list[Record]) -> list[Record]:
        return [set_one(record) for record in records]

    return setter


HELP_MARKERS = (
    "available commands",
    "syntax",
    "usage",
    "help",
    "example",
    "invalid",
    "unsupported",
    "not supported",
    "need to provide",
    "needs to be",
    "range 1-",
    "pick from",
    "positive",
    "number",
    "cancel",
    "aborted",
    "no changes",
    "try ",
    "cannot",
)

PROMPT_MARKERS = HELP_MARKERS + (
    "choose",
    "select",
    "not removed",
    "not modified",
    "not added",
    "nothing",
    "end of input",
    "eof",
)


def snapshot(db_handler: DatabaseHandler) -> list[dict]:
    return [record.to_dict() for record in db_handler.all_records()]


def assert_friendly(out: str, markers: tuple[str, ...] = HELP_MARKERS) -> None:
    text = out.lower()
    assert text.strip(), "expected a user-facing help or error message"
    assert "traceback" not in text
    assert "dispatch not implemented" not in text
    assert "not implemented for type" not in text
    assert any(marker in text for marker in markers), (
        f"expected helpful feedback, got:\n{out}"
    )


@pytest.fixture
def out_stream() -> io.StringIO:
    return io.StringIO()


def stdout_out_stream(text: str) -> int:
    return sys.stdout.write(text)


@pytest.fixture
def handler(db_handler: DatabaseHandler, tmp_path: Path, capsys):
    old_ctx = sinced.common._ctx
    sinced.common._ctx = Context(tmp_path)
    try:
        yield CommandHandler(db_handler, stdout_out_stream)
    finally:
        sinced.common._ctx = old_ctx


@pytest.fixture
def seeded_db(db_handler: DatabaseHandler) -> DatabaseHandler:
    db_handler.append_record(
        Record(
            "Shopping",
            date_created=FROZEN_NOW,
            category=FieldCategory("todo"),
            user_date=FieldDate(datetime(2024, 7, 1, tzinfo=UTC)),
        )
    )
    db_handler.append_record(
        Record(
            "Dentist",
            date_created=FROZEN_NOW,
            category=FieldCategory("home"),
            user_date=FieldDate(datetime(2024, 8, 1, tzinfo=UTC)),
        )
    )
    db_handler.append_record(
        Record(
            "Done task",
            date_created=FROZEN_NOW,
            category=FieldCategory("todo"),
            status=FieldStatus(RecordStatus.DONE),
        )
    )
    return db_handler
