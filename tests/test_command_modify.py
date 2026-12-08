from datetime import UTC, datetime

import pytest

from sinced.commands.modify_record import ModifyRecord
from sinced.database import DatabaseHandler
from sinced.record import Record, RecordStatus

from conftest import FROZEN_NOW


def rec(title: str, **kwargs) -> Record:
    return Record(title, date_created=FROZEN_NOW, **kwargs)


def records(db_handler: DatabaseHandler) -> list[Record]:
    return list(db_handler.all_records())


def mod(db_handler: DatabaseHandler, *params: str) -> ModifyRecord:
    cmd = ModifyRecord(db_handler, *params)
    cmd.execute()
    return cmd


def test_mod_renames_record(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(rec("Shopping"))

    mod(db_handler, "Shopping", "Groceries")

    assert [r.title for r in records(db_handler)] == ["Groceries"]


def test_mod_sets_category(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(rec("Shopping"))

    mod(db_handler, "Shopping", "@todo")

    assert records(db_handler)[0].category == "todo"


def test_mod_sets_status_case_insensitive(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(rec("Shopping"))

    mod(db_handler, "Shopping", "done")

    assert records(db_handler)[0].status == RecordStatus.DONE


def test_mod_sets_canceled_status(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(rec("Shopping"))

    mod(db_handler, "Shopping", "CANCELED")

    assert records(db_handler)[0].status == RecordStatus.CANCELED


def test_mod_keeps_untouched_fields(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(rec("Shopping", category="home"))

    mod(db_handler, "Shopping", "Groceries")

    record = records(db_handler)[0]
    assert record.category == "home"
    assert record.date_created == FROZEN_NOW


def test_mod_rename_undo_restores_title(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(rec("Shopping"))

    cmd = mod(db_handler, "Shopping", "Groceries")
    cmd.undo()

    assert [r.title for r in records(db_handler)] == ["Shopping"]
    assert len(records(db_handler)) == 1


def test_mod_status_undo_restores_status(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(rec("Shopping"))

    cmd = mod(db_handler, "Shopping", "done")
    cmd.undo()

    assert records(db_handler)[0].status == RecordStatus.ONGOING


def test_mod_category_undo_restores_category(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(rec("Shopping"))

    cmd = mod(db_handler, "Shopping", "@todo")
    cmd.undo()

    assert records(db_handler)[0].category is None


def test_mod_missing_title_prints_no_records(
    db_handler: DatabaseHandler, capsys
) -> None:
    db_handler.append_record(rec("Shopping"))

    mod(db_handler, "Ghost", "Whatever")

    assert capsys.readouterr().out == "No records found\n"


def test_mod_no_params_raises(db_handler: DatabaseHandler) -> None:
    with pytest.raises(
        ValueError, match=r"Syndax for mod command: `mod <title> <new option>`"
    ):
        mod(db_handler)


def test_mod_single_param_raises(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(rec("Shopping"))

    with pytest.raises(
        ValueError, match=r"Syndax for mod command: `mod <title> <new option>`"
    ):
        mod(db_handler, "Shopping")


def test_mod_delta_flag_is_unsupported(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(rec("Shopping"))

    with pytest.raises(ValueError, match="Unsupported modification"):
        mod(db_handler, "Shopping", "-w")


def test_mod_undo_without_modification_raises(db_handler: DatabaseHandler) -> None:
    cmd = ModifyRecord(db_handler, "Shopping", "done")

    with pytest.raises(ValueError, match="No task was modified, cannot `undo`"):
        cmd.undo()


# --- Items tracked in docs/TODO.md: these tests fail today and must pass
# --- once the corresponding TODO item is implemented.

@pytest.mark.xfail(
    reason="TODO: RecordDate.valid never accepts a date, so `mod X DD/MM/YYYY` "
    "renames the record instead of rescheduling it"
)
def test_mod_full_date_reschedules(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(rec("Shopping"))

    mod(db_handler, "Shopping", "25/12/2024")

    record = records(db_handler)[0]
    assert record.title == "Shopping"
    assert record.user_date == datetime(2024, 12, 25, tzinfo=UTC)


@pytest.mark.xfail(
    reason="TODO: RecordDate.valid never accepts a short date, so `mod X DD/MM` "
    "renames the record instead of rescheduling it"
)
def test_mod_short_date_reschedules(db_handler: DatabaseHandler) -> None:
    db_handler.append_record(rec("Shopping"))

    mod(db_handler, "Shopping", "25/12")

    record = records(db_handler)[0]
    assert record.title == "Shopping"
    assert record.user_date == datetime(2024, 12, 25, tzinfo=UTC)