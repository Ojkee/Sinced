from datetime import UTC, datetime

import pytest
from dateutil.relativedelta import relativedelta

from sinced.record import (
    FieldCategory,
    FieldDate,
    FieldStatus,
    Record,
    RecordStatus,
)

CREATED = datetime(2024, 6, 15, tzinfo=UTC)
DEADLINE = datetime(2024, 7, 1, tzinfo=UTC)


@pytest.mark.parametrize(
    "record",
    [
        pytest.param(Record("Shopping", date_created=CREATED), id="empty-optional"),
        pytest.param(
            Record(
                "Shopping",
                date_created=CREATED,
                category=FieldCategory("todo"),
                user_date=FieldDate(DEADLINE),
                recurring_delta=relativedelta(months=2),
                status=FieldStatus(RecordStatus.DONE),
            ),
            id="all-fields",
        ),
        pytest.param(
            Record(
                "Shopping",
                date_created=CREATED,
                category=FieldCategory("todo"),
                status=FieldStatus(RecordStatus.CANCELED),
            ),
            id="category-and-status",
        ),
        pytest.param(
            Record(
                "Shopping",
                date_created=CREATED,
                user_date=FieldDate(DEADLINE),
                recurring_delta=relativedelta(weeks=1),
            ),
            id="date-and-recurrence",
        ),
    ],
)
def test_record_round_trip_through_dict(record: Record) -> None:
    data = record.to_dict()

    restored = Record.from_dict(data)

    assert restored == record
    assert restored.to_dict() == data
