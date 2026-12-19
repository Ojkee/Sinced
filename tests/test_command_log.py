from datetime import UTC, datetime

from conftest import FROZEN_NOW
from dateutil.relativedelta import relativedelta

from sinced.commands.log_records import LogRecords
from sinced.database import DatabaseHandler
from sinced.record import Record, RecordStatus


def rec(title: str, **kwargs) -> Record:
    return Record(title, date_created=FROZEN_NOW, **kwargs)


def log(db_handler: DatabaseHandler, *params: str) -> str:
    out: list[str] = []
    LogRecords(db_handler, out.append, *params).execute()
    return "".join(out)


def test_log_no_params_logs_all(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(rec("Shopping"))
    db_handler.append_record(rec("Done task", status=RecordStatus.DONE))

    out = log(db_handler)

    assert out == "Shopping\nDone task\n"


def test_log_no_params_no_records(db_handler: DatabaseHandler) -> None:
    assert log(db_handler) == "No records\n"


def test_log_by_title(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(rec("Shopping"))
    db_handler.append_record(rec("Dentist"))

    assert log(db_handler, "Shopping") == "Shopping\n"


def test_log_by_title_includes_duplicates(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(
        rec("Shopping", user_date=datetime(2024, 7, 1, tzinfo=UTC))
    )
    db_handler.append_record(
        rec("Shopping", user_date=datetime(2024, 6, 20, tzinfo=UTC))
    )

    out = log(db_handler, "Shopping")

    assert out == (
        "Shopping - 20/06/2024\n"
        "Shopping - 01/07/2024\n"
    )


def test_log_by_category(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(rec("Shopping", category="todo"))
    db_handler.append_record(rec("Dentist", category="home"))

    assert log(db_handler, "@todo") == "Shopping\n"


def test_log_by_status_is_case_insensitive(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(rec("Shopping"))
    db_handler.append_record(rec("Done task", status=RecordStatus.DONE))

    out = log(db_handler, "done")

    assert out == "Done task\n"


def test_log_by_week_shows_only_upcoming_week(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(
        rec("This week", user_date=datetime(2024, 6, 18, tzinfo=UTC))
    )
    db_handler.append_record(
        rec("Next month", user_date=datetime(2024, 8, 1, tzinfo=UTC))
    )
    db_handler.append_record(rec("No date"))

    assert log(db_handler, "-w") == "This week - 18/06/2024\n"


def test_log_sorts_by_date_with_undated_last(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(rec("Undated"))
    db_handler.append_record(rec("Later", user_date=datetime(2024, 7, 1, tzinfo=UTC)))
    db_handler.append_record(rec("Sooner", user_date=datetime(2024, 6, 20, tzinfo=UTC)))

    lines = log(db_handler).splitlines()

    assert lines == ["Sooner - 20/06/2024", "Later - 01/07/2024", "Undated"]


def test_log_shows_next_appearance_of_recurring_record(
    db_handler: DatabaseHandler,
) -> None:
    db_handler.append_record(
        rec(
            "Rent",
            user_date=datetime(2024, 1, 15, tzinfo=UTC),
            recurring_delta=relativedelta(months=1),
        )
    )

    # The anchor is on the 15th, so the next appearance lands exactly
    # on the frozen "now" (2024-06-15), not the following month.
    assert log(db_handler) == "Rent - 15/06/2024\n"


def test_log_is_not_undoable(db_handler: DatabaseHandler) -> None:
    cmd = LogRecords(db_handler, print)

    assert cmd.undoable is False


# --- Items tracked in docs/TODO.md: these tests fail today and must pass
# --- once the corresponding TODO item is implemented.

def test_log_combines_category_and_week(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(
        rec(
            "Vaccination",
            category="health",
            user_date=datetime(2024, 6, 18, tzinfo=UTC),
        )
    )
    db_handler.append_record(
        rec(
            "Dentist",
            category="health",
            user_date=datetime(2024, 8, 1, tzinfo=UTC),
        )
    )

    out = log(db_handler, "@health", "-w")

    assert "Vaccination" in out
    assert "Dentist" not in out


def test_log_by_category_omits_category_suffix(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(
        rec(
            "Shopping",
            category="todo",
            user_date=datetime(2024, 6, 20, tzinfo=UTC),
        )
    )

    assert log(db_handler, "@todo") == "Shopping - 20/06/2024\n"


def test_log_by_category_includes_all_statuses(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(rec("Shopping", category="todo"))
    db_handler.append_record(
        rec("Groceries", category="todo", status=RecordStatus.DONE)
    )

    assert log(db_handler, "@todo") == "Shopping\nGroceries\n"


def test_log_combines_category_and_status(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(rec("Shopping", category="todo"))
    db_handler.append_record(
        rec("Groceries", category="todo", status=RecordStatus.DONE)
    )

    assert log(db_handler, "@todo", "done") == "Groceries\n"