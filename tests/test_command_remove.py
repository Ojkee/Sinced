from datetime import UTC, datetime

import pytest
from conftest import FROZEN_NOW

from sinced.commands.remove_records import RemoveRecords
from sinced.database import DatabaseHandler
from sinced.record import Record, RecordStatus


def rec(title: str, **kwargs) -> Record:
    return Record(title, date_created=FROZEN_NOW, **kwargs)


def titles(db_handler: DatabaseHandler) -> list[str]:
    return [r.title for r in db_handler.all_records()]


def rem(db_handler: DatabaseHandler, *params: str) -> RemoveRecords:
    cmd = RemoveRecords(db_handler, *params)
    cmd.execute()
    return cmd


def test_rem_no_params_raises(db_handler: DatabaseHandler) -> None:
    with pytest.raises(ValueError, match="Need to provide more context"):
        rem(db_handler)


def test_rem_by_title_removes_matching_record(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(rec("Shopping"))
    db_handler.append_record(rec("Dentist"))

    rem(db_handler, "Shopping")

    assert titles(db_handler) == ["Dentist"]


def test_rem_by_category(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(rec("Shopping", category="todo"))
    db_handler.append_record(rec("Rent", category="home"))

    rem(db_handler, "@todo")

    assert titles(db_handler) == ["Rent"]


def test_rem_by_status_is_case_insensitive(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(rec("Shopping"))
    db_handler.append_record(rec("Dentist", status=RecordStatus.DONE))

    rem(db_handler, "done")

    assert titles(db_handler) == ["Shopping"]


def test_rem_all_with_yes_deletes_everything(
    db_handler: DatabaseHandler, feed_stdin
) -> None:
    db_handler.append_record(rec("Shopping"))
    db_handler.append_record(rec("Dentist"))
    feed_stdin("y\n")

    rem(db_handler, "all")

    assert titles(db_handler) == []


def test_rem_all_with_no_keeps_everything(
    db_handler: DatabaseHandler, feed_stdin
) -> None:
    db_handler.append_record(rec("Shopping"))
    feed_stdin("n\n")

    rem(db_handler, "all")

    assert titles(db_handler) == ["Shopping"]


def test_rem_all_undo_restores_everything(
    db_handler: DatabaseHandler, feed_stdin
) -> None:
    db_handler.append_record(rec("Shopping"))
    db_handler.append_record(rec("Dentist"))

    feed_stdin("yes\n")
    rem(db_handler, "all").undo()

    assert sorted(titles(db_handler)) == ["Dentist", "Shopping"]


def test_rem_title_undo_restores_record(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(rec("Shopping"))

    cmd = rem(db_handler, "Shopping")
    cmd.undo()

    assert titles(db_handler) == ["Shopping"]


def test_rem_undo_without_removal_raises(db_handler: DatabaseHandler) -> None:
    cmd = RemoveRecords(db_handler, "Shopping")

    with pytest.raises(RuntimeError, match="No task was removed, cannot `undo`"):
        cmd.undo()


@pytest.mark.xfail(reason="Program should j")
def test_rem_title_undo_restores_all_duplicates(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(
        rec("Shopping", user_date=datetime(2024, 7, 1, tzinfo=UTC))
    )
    db_handler.append_record(
        rec("Shopping", user_date=datetime(2024, 8, 1, tzinfo=UTC))
    )

    cmd = rem(db_handler, "Shopping")
    cmd.undo()

    assert len(titles(db_handler)) == 2
