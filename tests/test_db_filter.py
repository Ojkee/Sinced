from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

import pytest
from conftest import FROZEN_NOW
from dateutil.relativedelta import relativedelta

from sinced.database import DatabaseHandler
from sinced.record import Record, RecordStatus, FieldCategory, FieldDate, FieldStatus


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
    return Record(title, date_created=FROZEN_NOW, **kwargs)


@dataclass
class Case:
    name: str
    all_records: list[Record]
    param: str
    expected: list[Record]


CASES: list[Case] = [
    Case(
        name="By Name",
        all_records=[
            rec("A"),
            rec("B"),
            rec("C"),
            rec("D"),
        ],
        param="C",
        expected=[rec("C")],
    ),
    Case(
        name="By Name with duplicates",
        all_records=[
            rec("A", user_date=FROZEN_NOW + relativedelta(days=1)),
            rec("B"),
            rec("A", user_date=FROZEN_NOW + relativedelta(days=2)),
        ],
        param="A",
        expected=[
            rec("A", user_date=FROZEN_NOW + relativedelta(days=1)),
            rec("A", user_date=FROZEN_NOW + relativedelta(days=2)),
        ],
    ),
    Case(
        name="By Category",
        all_records=[
            rec("A", category="foo"),
            rec("B"),
            rec("C", category="bar"),
            rec("D", category="foo"),
        ],
        param="@foo",
        expected=[rec("A", category="foo"), rec("D", category="foo")],
    ),
    Case(
        name="By Status",
        all_records=[
            rec("A", category="foo"),
            rec("B", status=RecordStatus.DONE),
            rec("C", category="bar", status=RecordStatus.DONE),
            rec("D", category="foo", status=RecordStatus.CANCELED),
        ],
        param="done",
        expected=[
            rec("B", status=RecordStatus.DONE),
            rec("C", category="bar", status=RecordStatus.DONE),
        ],
    ),
    Case(
        name="By Delta: Week",
        all_records=[
            rec("A", user_date=FROZEN_NOW + relativedelta(days=1)),
            rec("B"),
            rec("C"),
            rec("D"),
        ],
        param="-w",
        expected=[
            rec("A", user_date=FROZEN_NOW + relativedelta(days=1)),
        ],
    ),
    Case(
        name="By Delta: Year with recurring",
        all_records=[
            rec("A", user_date=FROZEN_NOW - relativedelta(years=3, months=2)),
            rec(
                "B",
                user_date=FROZEN_NOW - relativedelta(years=3, months=2),
                recurring_delta=relativedelta(years=1),
            ),
            rec("C"),
            rec("D", user_date=FROZEN_NOW + relativedelta(months=2)),
            rec("E", user_date=FROZEN_NOW + relativedelta(years=1, months=1)),
            rec(
                "F",
                user_date=FROZEN_NOW - relativedelta(years=1, months=11),
                recurring_delta=relativedelta(months=1),
            ),
        ],
        param="-y",
        expected=[
            rec(
                "B",
                user_date=FROZEN_NOW
                - relativedelta(years=3, months=2)
                + relativedelta(years=4),
                recurring_delta=relativedelta(years=1),
            ),
            rec("D", user_date=FROZEN_NOW + relativedelta(months=2)),
            rec(
                "F",
                user_date=FROZEN_NOW,
                recurring_delta=relativedelta(months=1),
            ),
        ],
    ),
]


@pytest.mark.parametrize("case", CASES, ids=lambda c: c.name)
def test_db_filtering(
    case: Case,
    db_handler: DatabaseHandler,
    precision_to_day: Callable,
) -> None:
    all_records = precision_to_day(case.all_records)
    expected = precision_to_day(case.expected)

    for record in all_records:
        db_handler.append_record(record)

    option = db_handler.option_of_param(case.param)
    result = db_handler.filter_by(option)
    assert result == expected


def test_db_filter_all_combines_criteria(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(
        rec(
            "A",
            category="foo",
            user_date=datetime(2024, 6, 18, tzinfo=UTC),
        )
    )
    db_handler.append_record(
        rec(
            "B",
            category="foo",
            user_date=datetime(2024, 8, 1, tzinfo=UTC),
        )
    )
    db_handler.append_record(
        rec(
            "C",
            category="bar",
            user_date=datetime(2024, 6, 18, tzinfo=UTC),
        )
    )

    result = db_handler.filter_by_all(
        db_handler.option_of_param("@foo"),
        db_handler.option_of_param("-w"),
    )

    assert result == [
        rec(
            "A",
            category="foo",
            user_date=datetime(2024, 6, 18, tzinfo=UTC),
        )
    ]


def test_filter_by_unsupported_type_raises(db_handler: DatabaseHandler) -> None:
    with pytest.raises(NotImplementedError, match="Log dispatch not implemented"):
        db_handler.filter_by(object())


def test_drop_by_record_removes_only_one_duplicate(
    db_handler: DatabaseHandler,
) -> None:
    db_handler.append_record(rec("Shopping"))
    db_handler.append_record(rec("Shopping"))

    db_handler.drop_by(rec("Shopping"))

    assert [r.title for r in db_handler.all_records()] == ["Shopping"]


def test_replace_record_updates_only_one_duplicate(
    db_handler: DatabaseHandler,
) -> None:
    first = rec("Shopping", user_date=datetime(2024, 7, 1, tzinfo=UTC))
    second = rec("Shopping", user_date=datetime(2024, 8, 1, tzinfo=UTC))
    db_handler.append_record(first)
    db_handler.append_record(second)
    replacement = rec("Groceries", user_date=datetime(2024, 8, 1, tzinfo=UTC))

    db_handler.replace_record(second, replacement)

    assert list(db_handler.all_records()) == [first, replacement]
