from datetime import UTC, datetime

import pytest
from conftest import TimeProviderStub
from dateutil.relativedelta import relativedelta

from sinced.record import FieldCategory, FieldDate, FieldStatus, Record, RecordStatus

def rec(title: str, **kwargs) -> Record:
    category = kwargs.get("category")
    if isinstance(category, str):
        kwargs["category"] = FieldCategory(category)
    user_date = kwargs.get("user_date")
    if isinstance(user_date, datetime):
        kwargs["user_date"] = FieldDate(user_date)
    status = kwargs.get("status")
    if isinstance(status, RecordStatus):
        kwargs["status"] = FieldStatus(status)
    return Record(title, **kwargs)


RECURRENCE_CASES = [
    pytest.param(
        datetime(2024, 1, 31, tzinfo=UTC),
        relativedelta(months=1),
        datetime(2024, 2, 1, tzinfo=UTC),
        datetime(2024, 2, 29, tzinfo=UTC),
        id="31st-monthly-into-leap-february",
    ),
    pytest.param(
        datetime(2024, 1, 31, tzinfo=UTC),
        relativedelta(months=1),
        datetime(2024, 3, 1, tzinfo=UTC),
        datetime(2024, 3, 31, tzinfo=UTC),
        id="31st-monthly-returns-to-31st-after-leap-february",
    ),
    pytest.param(
        datetime(2024, 1, 31, tzinfo=UTC),
        relativedelta(months=1),
        datetime(2024, 4, 1, tzinfo=UTC),
        datetime(2024, 4, 30, tzinfo=UTC),
        id="31st-monthly-clamps-to-30th-in-april",
    ),
    pytest.param(
        datetime(2024, 1, 31, tzinfo=UTC),
        relativedelta(months=1),
        datetime(2024, 5, 1, tzinfo=UTC),
        datetime(2024, 5, 31, tzinfo=UTC),
        id="31st-monthly-returns-to-31st-after-april",
    ),
    pytest.param(
        datetime(2023, 1, 31, tzinfo=UTC),
        relativedelta(months=1),
        datetime(2023, 2, 1, tzinfo=UTC),
        datetime(2023, 2, 28, tzinfo=UTC),
        id="31st-monthly-clamps-to-28th-in-non-leap-february",
    ),
    pytest.param(
        datetime(2023, 1, 31, tzinfo=UTC),
        relativedelta(months=1),
        datetime(2023, 3, 1, tzinfo=UTC),
        datetime(2023, 3, 31, tzinfo=UTC),
        id="31st-monthly-returns-to-31st-after-non-leap-february",
    ),
    pytest.param(
        datetime(2023, 1, 30, tzinfo=UTC),
        relativedelta(months=1),
        datetime(2023, 3, 1, tzinfo=UTC),
        datetime(2023, 3, 30, tzinfo=UTC),
        id="30th-monthly-returns-to-30th-after-february",
    ),
    pytest.param(
        datetime(2024, 2, 29, tzinfo=UTC),
        relativedelta(years=1),
        datetime(2025, 1, 1, tzinfo=UTC),
        datetime(2025, 2, 28, tzinfo=UTC),
        id="29th-february-yearly-clamps-in-non-leap-year",
    ),
    pytest.param(
        datetime(2024, 2, 29, tzinfo=UTC),
        relativedelta(years=1),
        datetime(2028, 1, 1, tzinfo=UTC),
        datetime(2028, 2, 29, tzinfo=UTC),
        id="29th-february-yearly-returns-in-leap-year",
    ),
    pytest.param(
        datetime(2024, 6, 1, tzinfo=UTC),
        relativedelta(weeks=1),
        datetime(2024, 6, 10, tzinfo=UTC),
        datetime(2024, 6, 15, tzinfo=UTC),
        id="weekly",
    ),
    pytest.param(
        datetime(2024, 6, 1, tzinfo=UTC),
        relativedelta(days=1),
        datetime(2024, 6, 5, tzinfo=UTC),
        datetime(2024, 6, 5, tzinfo=UTC),
        id="daily",
    ),
    pytest.param(
        datetime(2024, 7, 1, tzinfo=UTC),
        relativedelta(months=1),
        datetime(2024, 6, 15, tzinfo=UTC),
        datetime(2024, 7, 1, tzinfo=UTC),
        id="already-in-future",
    ),
]


@pytest.mark.parametrize(
    ("user_date", "recurring_delta", "now", "expected"),
    RECURRENCE_CASES,
)
def test_next_appearance(
    user_date: datetime,
    recurring_delta: relativedelta,
    now: datetime,
    expected: datetime,
) -> None:
    record = rec(
        "task",
        date_created=datetime(2024, 1, 1, tzinfo=UTC),
        user_date=user_date,
        recurring_delta=recurring_delta,
    )

    result = record.next_appearance(TimeProviderStub(now))

    assert result.user_date.date == expected
    assert result.date_created == record.date_created
    assert result.title == record.title
    assert result.recurring_delta == recurring_delta
    assert record.user_date.date == user_date


def test_next_appearance_without_recurrence_returns_self() -> None:
    record = rec("one-off", user_date=datetime(2024, 1, 1, tzinfo=UTC))
    tp = TimeProviderStub(datetime(2024, 6, 15, tzinfo=UTC))
    result = record.next_appearance(time_now=tp)

    assert result is record


@pytest.mark.parametrize(
    "delta",
    [relativedelta(), relativedelta(months=-1), relativedelta(days=-2)],
)
def test_next_appearance_with_non_positive_delta_returns_self(
    delta: relativedelta,
) -> None:
    record = rec(
        "task",
        user_date=datetime(2024, 1, 1, tzinfo=UTC),
        recurring_delta=delta,
    )
    tp = TimeProviderStub(datetime(2024, 6, 15, tzinfo=UTC))

    result = record.next_appearance(time_now=tp)

    assert result is record


@pytest.mark.parametrize(
    ("anchor", "expected_next"),
    [
        (datetime(2024, 1, 10, tzinfo=UTC), datetime(2024, 7, 10, tzinfo=UTC)),
        (datetime(2024, 1, 15, tzinfo=UTC), datetime(2024, 6, 15, tzinfo=UTC)),
        (datetime(2024, 6, 10, tzinfo=UTC), datetime(2024, 7, 10, tzinfo=UTC)),
    ],
)
def test_done_recurring_becomes_ongoing_on_next_appearance(
    anchor: datetime,
    expected_next: datetime,
) -> None:
    record = rec(
        "Pay rent",
        date_created=datetime(2024, 1, 1, tzinfo=UTC),
        user_date=anchor,
        recurring_delta=relativedelta(months=1),
        status=RecordStatus.DONE,
    )

    result = record.next_appearance(TimeProviderStub(datetime(2024, 6, 15, tzinfo=UTC)))

    assert result.user_date.date == expected_next
    assert result.status.status == RecordStatus.ONGOING


def test_done_recurring_before_deadline_stays_done() -> None:
    future = datetime(2024, 7, 1, tzinfo=UTC)
    record = rec(
        "Pay rent",
        date_created=datetime(2024, 1, 1, tzinfo=UTC),
        user_date=future,
        recurring_delta=relativedelta(months=1),
        status=RecordStatus.DONE,
    )

    result = record.next_appearance(TimeProviderStub(datetime(2024, 6, 15, tzinfo=UTC)))

    assert result.user_date.date == future
    assert result.status.status == RecordStatus.DONE


def test_done_recurring_due_now_stays_done_until_next_occurrence() -> None:
    now = datetime(2024, 6, 15, tzinfo=UTC)
    record = rec(
        "Pay rent",
        date_created=datetime(2024, 1, 1, tzinfo=UTC),
        user_date=now,
        recurring_delta=relativedelta(months=1),
        status=RecordStatus.DONE,
    )

    result = record.next_appearance(TimeProviderStub(now))

    assert result.user_date.date == now
    assert result.status.status == RecordStatus.DONE


def test_ongoing_recurring_stays_ongoing_on_next_appearance() -> None:
    record = rec(
        "Pay rent",
        date_created=datetime(2024, 1, 1, tzinfo=UTC),
        user_date=datetime(2024, 1, 10, tzinfo=UTC),
        recurring_delta=relativedelta(months=1),
        status=RecordStatus.ONGOING,
    )

    result = record.next_appearance(TimeProviderStub(datetime(2024, 6, 15, tzinfo=UTC)))

    assert result.user_date.date == datetime(2024, 7, 10, tzinfo=UTC)
    assert result.status.status == RecordStatus.ONGOING


def test_done_non_recurring_stays_done() -> None:
    record = rec(
        "One off",
        date_created=datetime(2024, 1, 1, tzinfo=UTC),
        user_date=datetime(2024, 1, 10, tzinfo=UTC),
        status=RecordStatus.DONE,
    )

    result = record.next_appearance(TimeProviderStub(datetime(2024, 6, 15, tzinfo=UTC)))

    assert result is record
    assert result.status.status == RecordStatus.DONE
