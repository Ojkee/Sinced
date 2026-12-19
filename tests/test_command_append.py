from datetime import UTC, datetime

import pytest
from conftest import FROZEN_NOW, TimeProviderStub
from dateutil.relativedelta import relativedelta

from sinced.commands.append_record import AppendRecord
from sinced.database import DatabaseHandler
from sinced.record import Record


def rec(title: str, **kwargs) -> Record:
    return Record(title, date_created=FROZEN_NOW, **kwargs)


def titles(db_handler: DatabaseHandler) -> list[str]:
    return [r.title for r in db_handler.all_records()]


def test_append_by_title(db_handler: DatabaseHandler) -> None:
    AppendRecord(db_handler, "Shopping").execute()

    assert titles(db_handler) == ["Shopping"]


def test_append_sets_frozen_creation_date(db_handler: DatabaseHandler) -> None:
    AppendRecord(db_handler, "Shopping").execute()

    assert next(iter(db_handler.all_records())).date_created == FROZEN_NOW


def test_append_with_category(db_handler: DatabaseHandler) -> None:
    AppendRecord(db_handler, "@todo", "Shopping").execute()

    assert next(iter(db_handler.all_records())).category == "todo"


def test_append_with_deadline(db_handler: DatabaseHandler) -> None:
    AppendRecord(db_handler, "Pay rent", "25/12/2024").execute()

    record = next(iter(db_handler.all_records()))
    assert record.user_date == datetime(2024, 12, 25, tzinfo=UTC)


def test_append_recurring_monthly(db_handler: DatabaseHandler) -> None:
    AppendRecord(db_handler, "Pay rent", "25/12/2024", "-m").execute()

    record = next(iter(db_handler.all_records()))
    assert record.recurring_delta == relativedelta(months=1)


def test_append_recurring_with_count(db_handler: DatabaseHandler) -> None:
    AppendRecord(db_handler, "Pay rent", "25/12/2024", "-m", "2").execute()

    record = next(iter(db_handler.all_records()))
    assert record.recurring_delta == relativedelta(months=2)


def test_append_recurring_bad_count_raises(db_handler: DatabaseHandler) -> None:
    with pytest.raises(ValueError, match="Value after -w needs to be a number"):
        AppendRecord(db_handler, "Pay rent", "25/12/2024", "-w", "abc").execute()


@pytest.mark.parametrize("count", ["0", "-1"])
def test_append_recurring_count_must_be_positive(
    db_handler: DatabaseHandler, count: str
) -> None:
    with pytest.raises(
        ValueError, match="Value after -w needs to be a positive number"
    ):
        AppendRecord(db_handler, "Pay rent", "25/12/2024", "-w", count).execute()


def test_append_recurring_invalid_flag_raises(db_handler: DatabaseHandler) -> None:
    with pytest.raises(ValueError, match="Invalid flag: x"):
        AppendRecord(db_handler, "Pay rent", "25/12/2024", "-x").execute()


def test_duplicate_title_prompts_and_decline(
    db_handler: DatabaseHandler,
    feed_stdin,
    capsys,
) -> None:
    db_handler.append_record(rec("Shopping"))
    feed_stdin("n\n")

    AppendRecord(db_handler, "Shopping").execute()

    captured = capsys.readouterr()
    assert "Found record with similar title: `Shopping`" in captured.out
    assert titles(db_handler) == ["Shopping"]


def test_duplicate_title_accept_adds_copy(
    db_handler: DatabaseHandler,
    feed_stdin,
) -> None:
    db_handler.append_record(rec("Shopping"))
    feed_stdin("y\n")

    AppendRecord(db_handler, "Shopping").execute()

    assert sorted(titles(db_handler)) == ["Shopping", "Shopping"]


def test_duplicate_title_accept_is_case_insensitive(
    db_handler: DatabaseHandler,
    feed_stdin,
) -> None:
    db_handler.append_record(rec("Shopping"))
    feed_stdin("Y\n")

    AppendRecord(db_handler, "Shopping").execute()

    assert sorted(titles(db_handler)) == ["Shopping", "Shopping"]


def test_similar_title_at_min_length_prompts(
    db_handler: DatabaseHandler,
    feed_stdin,
    capsys,
) -> None:
    db_handler.append_record(rec("Shopping"))
    feed_stdin("n\n")

    AppendRecord(db_handler, "Shoppin").execute()

    assert "Found record with similar title: `Shopping`" in capsys.readouterr().out
    assert titles(db_handler) == ["Shopping"]


def test_undo_removes_appended_record(db_handler: DatabaseHandler) -> None:
    cmd = AppendRecord(db_handler, "Shopping")
    cmd.execute()

    cmd.undo()

    assert titles(db_handler) == []


def test_undo_after_accepted_duplicate_keeps_original(
    db_handler: DatabaseHandler,
    feed_stdin,
) -> None:
    db_handler.append_record(rec("Shopping"))
    feed_stdin("y\n")
    cmd = AppendRecord(db_handler, "Shopping")
    cmd.execute()
    assert titles(db_handler) == ["Shopping", "Shopping"]

    cmd.undo()

    assert titles(db_handler) == ["Shopping"]


def test_undo_without_add_raises(db_handler: DatabaseHandler) -> None:
    cmd = AppendRecord(db_handler, "Shopping")

    with pytest.raises(RuntimeError, match="No task was added"):
        cmd.undo()


def test_append_ddmmyyyy_in_4param_recurring(
    db_handler: DatabaseHandler,
) -> None:
    AppendRecord(db_handler, "Pay rent", "25/12/2024", "-m", "1").execute()

    record = next(iter(db_handler.all_records()))
    assert record.user_date == datetime(2024, 12, 25, tzinfo=UTC)
    assert record.recurring_delta == relativedelta(months=1)


def test_undo_after_declined_duplicate_is_not_possible(
    db_handler: DatabaseHandler,
    feed_stdin,
) -> None:
    db_handler.append_record(rec("Shopping"))
    cmd = AppendRecord(db_handler, "Shopping")
    feed_stdin("n\n")
    cmd.execute()

    with pytest.raises(RuntimeError, match="No task was added"):
        cmd.undo()


def test_incomplete_add_shows_helpful_message(
    db_handler: DatabaseHandler,
) -> None:
    with pytest.raises(ValueError) as exc_info:
        AppendRecord(db_handler, "@category").execute()

    message = str(exc_info.value)
    assert "Syntax for add command" in message
    assert "INVALID INPUT" not in message
    assert "TODO" not in message
    assert "add" in message


def test_time_provider_stub_is_passed_through(
    db_handler: DatabaseHandler,
    time_stub: TimeProviderStub,
) -> None:
    AppendRecord(db_handler, "Shopping").execute()

    assert db_handler.time_provider is time_stub
