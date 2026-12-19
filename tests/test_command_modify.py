from datetime import UTC, datetime

import pytest
from conftest import (
    FROZEN_NOW,
    HELP_MARKERS,
    PROMPT_MARKERS,
    assert_friendly,
    snapshot,
)

from sinced.commands.modify_record import ModifyRecord
from sinced.database import DatabaseHandler
from sinced.record import Record, RecordStatus

xfail_cli = pytest.mark.xfail(
    strict=True,
    reason="planned: invalid mod input should show friendly help",
)

MOD_INVALID_CLI_CASES = [
    pytest.param(("mod",), id="no-params"),
    pytest.param(("mod", "Shopping"), id="missing-option"),
    pytest.param(("mod", "Shopping", "-w"), id="unsupported-week"),
    pytest.param(("mod", "Shopping", "-d"), id="unsupported-day"),
    pytest.param(("mod", "Shopping", "-m"), id="unsupported-month"),
    pytest.param(("mod", "Shopping", "-y"), id="unsupported-year"),
    pytest.param(("mod", "Shopping", "-x"), id="unknown-flag"),
    pytest.param(("mod", "Shopping", "31/02/2024"), id="invalid-date"),
    pytest.param(("mod", "Shopping", "2024-12-25"), id="wrong-date-format"),
    pytest.param(("mod", "Shopping", "Groceries", "extra"), id="extra-param"),
]


def rec(title: str, **kwargs) -> Record:
    return Record(title, date_created=FROZEN_NOW, **kwargs)


def records(db_handler: DatabaseHandler) -> list[Record]:
    return list(db_handler.all_records())


def mod(db_handler: DatabaseHandler, out_stream, *params: str) -> ModifyRecord:
    cmd = ModifyRecord(db_handler, out_stream.write, *params)
    cmd.execute()
    return cmd


def test_mod_renames_record(db_handler: DatabaseHandler, out_stream) -> None:
    db_handler.append_record(rec("Shopping"))

    mod(db_handler, out_stream, "Shopping", "Groceries")

    assert [r.title for r in records(db_handler)] == ["Groceries"]


def test_mod_sets_category(db_handler: DatabaseHandler, out_stream) -> None:
    db_handler.append_record(rec("Shopping"))

    mod(db_handler, out_stream, "Shopping", "@todo")

    assert records(db_handler)[0].category == "todo"


def test_mod_sets_status_case_insensitive(
    db_handler: DatabaseHandler, out_stream
) -> None:
    db_handler.append_record(rec("Shopping"))

    mod(db_handler, out_stream, "Shopping", "done")

    assert records(db_handler)[0].status == RecordStatus.DONE


def test_mod_sets_canceled_status(db_handler: DatabaseHandler, out_stream) -> None:
    db_handler.append_record(rec("Shopping"))

    mod(db_handler, out_stream, "Shopping", "CANCELED")

    assert records(db_handler)[0].status == RecordStatus.CANCELED


def test_mod_keeps_untouched_fields(db_handler: DatabaseHandler, out_stream) -> None:
    db_handler.append_record(rec("Shopping", category="home"))

    mod(db_handler, out_stream, "Shopping", "Groceries")

    record = records(db_handler)[0]
    assert record.category == "home"
    assert record.date_created == FROZEN_NOW


def test_mod_rename_undo_restores_title(
    db_handler: DatabaseHandler, out_stream
) -> None:
    db_handler.append_record(rec("Shopping"))

    cmd = mod(db_handler, out_stream, "Shopping", "Groceries")
    cmd.undo()

    assert [r.title for r in records(db_handler)] == ["Shopping"]
    assert len(records(db_handler)) == 1


def test_mod_status_undo_restores_status(
    db_handler: DatabaseHandler, out_stream
) -> None:
    db_handler.append_record(rec("Shopping"))

    cmd = mod(db_handler, out_stream, "Shopping", "done")
    cmd.undo()

    assert records(db_handler)[0].status == RecordStatus.ONGOING


def test_mod_category_undo_restores_category(
    db_handler: DatabaseHandler, out_stream
) -> None:
    db_handler.append_record(rec("Shopping"))

    cmd = mod(db_handler, out_stream, "Shopping", "@todo")
    cmd.undo()

    assert records(db_handler)[0].category is None


def test_mod_missing_title_prints_no_records(
    db_handler: DatabaseHandler, out_stream
) -> None:
    db_handler.append_record(rec("Shopping"))

    mod(db_handler, out_stream, "Ghost", "Whatever")

    assert out_stream.getvalue() == "No records found"


def test_mod_no_params_raises(db_handler: DatabaseHandler, out_stream) -> None:
    with pytest.raises(
        ValueError, match=r"Syntax for mod command: `mod <title> <new option>`"
    ):
        mod(db_handler, out_stream)


def test_mod_single_param_raises(db_handler: DatabaseHandler, out_stream) -> None:
    db_handler.append_record(rec("Shopping"))

    with pytest.raises(
        ValueError, match=r"Syntax for mod command: `mod <title> <new option>`"
    ):
        mod(db_handler, out_stream, "Shopping")


def test_mod_delta_flag_is_unsupported(
    db_handler: DatabaseHandler, out_stream
) -> None:
    db_handler.append_record(rec("Shopping"))

    with pytest.raises(ValueError, match="Unsupported modification"):
        mod(db_handler, out_stream, "Shopping", "-w")


def test_mod_undo_without_modification_raises(
    db_handler: DatabaseHandler, out_stream
) -> None:
    cmd = ModifyRecord(db_handler, out_stream.write, "Shopping", "done")

    with pytest.raises(ValueError, match="No task was modified, cannot `undo`"):
        cmd.undo()


def test_mod_full_date_reschedules(db_handler: DatabaseHandler, out_stream) -> None:
    db_handler.append_record(rec("Shopping"))

    mod(db_handler, out_stream, "Shopping", "25/12/2024")

    record = records(db_handler)[0]
    assert record.title == "Shopping"
    assert record.user_date == datetime(2024, 12, 25, tzinfo=UTC)


def test_mod_short_date_reschedules(db_handler: DatabaseHandler, out_stream) -> None:
    db_handler.append_record(rec("Shopping"))

    mod(db_handler, out_stream, "Shopping", "25/12")

    record = records(db_handler)[0]
    assert record.title == "Shopping"
    assert record.user_date == datetime(2024, 12, 25, tzinfo=UTC)


def test_mod_date_undo_restores_previous_deadline(
    db_handler: DatabaseHandler,
    out_stream,
) -> None:
    db_handler.append_record(
        rec("Shopping", user_date=datetime(2024, 7, 1, tzinfo=UTC))
    )

    cmd = mod(db_handler, out_stream, "Shopping", "25/12/2024")
    cmd.undo()

    assert records(db_handler)[0].user_date == datetime(2024, 7, 1, tzinfo=UTC)


def test_mod_duplicate_title_picks_numbered_record(
    db_handler: DatabaseHandler,
    out_stream,
    feed_stdin,
    capsys,
) -> None:
    db_handler.append_record(
        rec("Shopping", user_date=datetime(2024, 7, 1, tzinfo=UTC))
    )
    db_handler.append_record(
        rec("Shopping", user_date=datetime(2024, 8, 1, tzinfo=UTC))
    )
    feed_stdin("2\n")

    cmd = mod(db_handler, out_stream, "Shopping", "Groceries")

    out = capsys.readouterr().out
    assert "[1] - Shopping - 01/07/2024" in out
    assert "[2] - Shopping - 01/08/2024" in out
    assert [(r.title, r.user_date) for r in records(db_handler)] == [
        ("Shopping", datetime(2024, 7, 1, tzinfo=UTC)),
        ("Groceries", datetime(2024, 8, 1, tzinfo=UTC)),
    ]

    cmd.undo()
    assert [r.title for r in records(db_handler)] == ["Shopping", "Shopping"]


@xfail_cli
@pytest.mark.parametrize("args", MOD_INVALID_CLI_CASES)
def test_mod_invalid_cli_input_shows_help_and_changes_nothing(
    handler,
    seeded_db: DatabaseHandler,
    feed_stdin,
    capsys,
    args: tuple[str, ...],
) -> None:
    before = snapshot(seeded_db)
    feed_stdin("n\n")

    with handler:
        handler.run(*args)

    assert_friendly(capsys.readouterr().out, HELP_MARKERS)
    assert snapshot(seeded_db) == before


MOD_INVALID_ANSWERS = [
    pytest.param("abc\n", id="text"),
    pytest.param("0\n", id="zero"),
    pytest.param("3\n", id="out-of-range"),
    pytest.param("-1\n", id="negative"),
    pytest.param("1.5\n", id="float"),
    pytest.param("\n", id="empty-line"),
    pytest.param("", id="eof"),
]


@xfail_cli
@pytest.mark.parametrize("answer", MOD_INVALID_ANSWERS)
def test_mod_duplicate_invalid_selection_shows_friendly_feedback(
    handler,
    db_handler: DatabaseHandler,
    feed_stdin,
    capsys,
    answer: str,
) -> None:
    for month in (7, 8):
        db_handler.append_record(
            rec("Shopping", user_date=datetime(2024, month, 1, tzinfo=UTC))
        )
    before = snapshot(db_handler)
    feed_stdin(answer)

    with handler:
        handler.run("mod", "Shopping", "Groceries")

    assert_friendly(capsys.readouterr().out, PROMPT_MARKERS)
    assert snapshot(db_handler) == before
