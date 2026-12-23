from datetime import UTC, datetime

import pytest
from conftest import FROZEN_NOW, snapshot
from dateutil.relativedelta import relativedelta

from sinced.commands.command_log import LogRecords
from sinced.database import DatabaseHandler
from sinced.record import FieldStatus, Record, RecordStatus, FieldCategory, FieldDate

xfail_features = pytest.mark.xfail(
    strict=True,
    reason="planned log features (-o/-i/date) are not implemented yet",
)
xfail_cli = pytest.mark.xfail(
    strict=True,
    reason="invalid log syntax should show friendly help (not implemented yet)",
)
xfail_validation = pytest.mark.xfail(
    strict=True,
    reason="invalid log input should raise ValueError gracefully (not implemented yet)",
)

LOG_SYNTAX_CLI_CASES = [
    pytest.param(("log", "@"), id="empty-category"),
]

LOG_VALUE_ERROR_CLI_CASES = [
    pytest.param(("log", "-x"), id="unknown-short-flag"),
    pytest.param(("log", "--unknown"), id="unknown-long-flag"),
    pytest.param(("log", "31/02/2024"), id="invalid-date"),
    pytest.param(("log", "99/99"), id="invalid-short-date"),
    pytest.param(("log", "-w", "-x"), id="valid-and-unknown-flag"),
    pytest.param(("log", "-o", "-x"), id="overdue-and-unknown-flag"),
    pytest.param(("log", "-i", "-x"), id="info-and-unknown-flag"),
    pytest.param(("log", "31/02/2024", "-i"), id="invalid-date-with-info"),
    pytest.param(("log", "-o", "31/02/2024"), id="overdue-with-invalid-date"),
]


def date_forms(value: datetime) -> tuple[str, ...]:
    return (value.strftime("%d/%m/%Y"), value.date().isoformat())


def assert_detail(out: str, label: str, forms: tuple[str, ...]) -> None:
    text = out.lower()
    assert any(
        form.lower() in text for form in forms
    ), f"missing {label}; expected one of {forms!r} in:\n{out}"


def assert_recurrence_detail(out: str, amount: int, unit: str) -> None:
    singular = unit.removesuffix("s")
    forms = (
        f"{unit}=+{amount}",
        f"{unit}={amount}",
        f'"{unit}": {amount}',
        f"{amount} {unit}",
        f"{amount} {singular}",
    )
    assert_detail(out, "recurrence", forms)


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

    assert out == ("Shopping - 20/06/2024\n" "Shopping - 01/07/2024\n")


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


def test_log_is_not_undoable(db_handler: DatabaseHandler, out_stream) -> None:
    cmd = LogRecords(db_handler, out_stream.write)

    assert cmd.undoable is False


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


# --- Planned log features: overdue (-o), info (-i) and logging by date.


def test_log_overdue_no_records(db_handler: DatabaseHandler) -> None:
    assert log(db_handler, "-o") == "No records\n"


def test_log_info_no_records(db_handler: DatabaseHandler) -> None:
    assert log(db_handler, "-i") == "No records\n"


@xfail_features
def test_log_overdue_shows_records_with_effective_deadline_past_regardless_of_status(
    db_handler: DatabaseHandler,
) -> None:
    db_handler.append_record(
        rec("Old overdue", user_date=FROZEN_NOW - relativedelta(days=2))
    )
    db_handler.append_record(
        rec("Recent overdue", user_date=FROZEN_NOW - relativedelta(days=1))
    )
    db_handler.append_record(
        rec(
            "Done overdue",
            user_date=FROZEN_NOW - relativedelta(days=3),
            status=RecordStatus.DONE,
        )
    )
    db_handler.append_record(
        rec(
            "Canceled overdue",
            user_date=FROZEN_NOW - relativedelta(days=4),
            status=RecordStatus.CANCELED,
        )
    )
    db_handler.append_record(
        rec("Future", user_date=FROZEN_NOW + relativedelta(days=1))
    )
    db_handler.append_record(rec("No date"))
    db_handler.append_record(rec("Exact now", user_date=FROZEN_NOW))
    db_handler.append_record(
        rec(
            "Recurring future",
            user_date=datetime(2024, 5, 20, tzinfo=UTC),
            recurring_delta=relativedelta(months=1),
        )
    )

    assert log(db_handler, "-o") == (
        "Canceled overdue - 11/06/2024\n"
        "Done overdue - 12/06/2024\n"
        "Old overdue - 13/06/2024\n"
        "Recent overdue - 14/06/2024\n"
    )


@xfail_features
def test_log_overdue_combines_with_category(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(
        rec(
            "Health overdue",
            category="health",
            user_date=FROZEN_NOW - relativedelta(days=1),
        )
    )
    db_handler.append_record(
        rec(
            "Home overdue",
            category="home",
            user_date=FROZEN_NOW - relativedelta(days=1),
        )
    )

    out = log(db_handler, "@health", "-o")

    assert "Health overdue" in out
    assert "Home overdue" not in out


@xfail_features
def test_log_info_shows_details_for_every_displayed_record(
    db_handler: DatabaseHandler,
) -> None:
    rent_deadline = datetime(2024, 7, 1, tzinfo=UTC)
    rent_created = datetime(2024, 6, 1, tzinfo=UTC)
    dentist_deadline = datetime(2024, 7, 5, tzinfo=UTC)
    dentist_created = datetime(2024, 6, 2, tzinfo=UTC)
    db_handler.append_record(
        rec(
            "Pay rent",
            category="bills",
            user_date=rent_deadline,
            date_created=rent_created,
            recurring_delta=relativedelta(months=2),
            status=RecordStatus.DONE,
        )
    )
    db_handler.append_record(
        rec(
            "Dentist",
            category="health",
            user_date=dentist_deadline,
            date_created=dentist_created,
            status=RecordStatus.CANCELED,
        )
    )

    out = log(db_handler, "-i")

    assert_detail(out, "first title", ("Pay rent",))
    assert_detail(out, "first category", ("bills", "@bills"))
    assert_detail(out, "first deadline", date_forms(rent_deadline))
    assert_detail(out, "first creation date", date_forms(rent_created))
    assert_detail(out, "first status", ("DONE",))
    assert_recurrence_detail(out, 2, "months")

    assert_detail(out, "second title", ("Dentist",))
    assert_detail(out, "second category", ("health", "@health"))
    assert_detail(out, "second deadline", date_forms(dentist_deadline))
    assert_detail(out, "second creation date", date_forms(dentist_created))
    assert_detail(out, "second status", ("CANCELED",))


@xfail_features
def test_log_info_combines_with_category_filter(
    db_handler: DatabaseHandler,
) -> None:
    db_handler.append_record(
        rec("Pay rent", category="bills", user_date=datetime(2024, 7, 1, tzinfo=UTC))
    )
    db_handler.append_record(
        rec("Dentist", category="health", user_date=datetime(2024, 7, 5, tzinfo=UTC))
    )

    out = log(db_handler, "@bills", "-i")

    assert "Pay rent" in out
    assert "bills" in out or "@bills" in out
    assert "Dentist" not in out


@xfail_features
def test_log_overdue_and_info_can_be_combined(
    db_handler: DatabaseHandler,
) -> None:
    db_handler.append_record(
        rec(
            "Old task",
            category="bills",
            user_date=FROZEN_NOW - relativedelta(days=1),
            status=RecordStatus.ONGOING,
        )
    )
    db_handler.append_record(
        rec(
            "Future task",
            category="bills",
            user_date=FROZEN_NOW + relativedelta(days=1),
            status=RecordStatus.ONGOING,
        )
    )

    out = log(db_handler, "-o", "-i")

    assert "Old task" in out
    assert "Future task" not in out
    assert "bills" in out or "@bills" in out
    assert "ONGOING" in out
    assert "14/06/2024" in out or "2024-06-14" in out


@xfail_features
def test_log_help_documents_overdue_and_info_flags(
    db_handler: DatabaseHandler,
    out_stream,
) -> None:
    help_text = LogRecords(db_handler, out_stream.write).help

    assert "-o" in help_text
    assert "-i" in help_text
    assert "overdue" in help_text.lower()
    assert "info" in help_text.lower()


@xfail_features
def test_log_by_full_date(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(
        rec("Holiday", user_date=datetime(2024, 12, 25, tzinfo=UTC))
    )
    db_handler.append_record(
        rec("Other day", user_date=datetime(2024, 12, 26, tzinfo=UTC))
    )
    db_handler.append_record(rec("No date"))

    assert log(db_handler, "25/12/2024") == "Holiday - 25/12/2024\n"


@xfail_features
def test_log_by_full_date_includes_duplicates_and_excludes_other_days(
    db_handler: DatabaseHandler,
) -> None:
    db_handler.append_record(rec("Party", user_date=datetime(2024, 12, 25, tzinfo=UTC)))
    db_handler.append_record(rec("Party", user_date=datetime(2024, 12, 25, tzinfo=UTC)))
    db_handler.append_record(
        rec("Next day", user_date=datetime(2024, 12, 26, tzinfo=UTC))
    )

    out = log(db_handler, "25/12/2024")

    assert out.count("Party - 25/12/2024") == 2
    assert "Next day" not in out


@xfail_features
def test_log_by_short_date_uses_next_occurrence(
    db_handler: DatabaseHandler,
) -> None:
    db_handler.append_record(
        rec("This year", user_date=datetime(2024, 12, 25, tzinfo=UTC))
    )
    db_handler.append_record(
        rec("Next year", user_date=datetime(2025, 12, 25, tzinfo=UTC))
    )

    assert log(db_handler, "25/12") == "This year - 25/12/2024\n"


@xfail_features
def test_log_by_date_combines_with_category_and_status(
    db_handler: DatabaseHandler,
) -> None:
    deadline = datetime(2024, 12, 25, tzinfo=UTC)
    for title, category, status in [
        ("Health ongoing", "health", "ONGOING"),
        ("Health done", "health", "DONE"),
        ("Home done", "home", "DONE"),
    ]:
        status_field = FieldStatus().parse(status)
        assert status_field is not None
        db_handler.append_record(
            rec(
                title,
                category=category,
                user_date=deadline,
                status=status_field.status,
            )
        )

    health = log(db_handler, "@health", "25/12/2024")
    assert "Health ongoing" in health
    assert "Health done" in health
    assert "Home done" not in health

    done = log(db_handler, "@health", "done", "25/12/2024")
    assert "Health done" in done
    assert "Health ongoing" not in done
    assert "Home done" not in done


@xfail_features
def test_log_by_date_works_with_info_flag(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(
        rec(
            "Holiday",
            category="travel",
            user_date=datetime(2024, 12, 25, tzinfo=UTC),
            date_created=datetime(2024, 6, 1, tzinfo=UTC),
        )
    )

    out = log(db_handler, "25/12/2024", "-i")

    assert "Holiday" in out
    assert "travel" in out or "@travel" in out
    assert "25/12/2024" in out or "2024-12-25" in out
    assert "01/06/2024" in out or "2024-06-01" in out
    assert "ONGOING" in out


@xfail_features
@pytest.mark.parametrize("param", ["31/02/2024", "99/99", "-x", "--date"])
def test_log_invalid_date_or_option_raises_value_error(
    db_handler: DatabaseHandler,
    param: str,
) -> None:
    db_handler.append_record(
        rec("Holiday", user_date=datetime(2024, 12, 25, tzinfo=UTC))
    )
    with pytest.raises(ValueError):
        log(db_handler, param)


@xfail_cli
@pytest.mark.parametrize("args", LOG_SYNTAX_CLI_CASES)
def test_log_invalid_syntax_shows_help_and_changes_nothing(
    handler,
    seeded_db: DatabaseHandler,
    capsys,
    args: tuple[str, ...],
) -> None:
    before = snapshot(seeded_db)

    with handler:
        handler.run(*args)

    out = capsys.readouterr().out
    assert "Invalid syntax" in out
    assert "log" in out
    assert snapshot(seeded_db) == before


@xfail_validation
@pytest.mark.parametrize("args", LOG_VALUE_ERROR_CLI_CASES)
def test_log_invalid_input_propagates_value_error_and_changes_nothing(
    handler,
    seeded_db: DatabaseHandler,
    args: tuple[str, ...],
) -> None:
    before = snapshot(seeded_db)

    with pytest.raises(ValueError), handler:
        handler.run(*args)

    assert snapshot(seeded_db) == before
