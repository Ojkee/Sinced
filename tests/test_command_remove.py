from datetime import UTC, datetime

import pytest
from conftest import FROZEN_NOW, snapshot

from sinced.commands.command_error import CommandSyntaxError
from sinced.commands.command_remove import RemoveRecords
from sinced.database import DatabaseHandler
from sinced.record import Record, RecordStatus, FieldCategory, FieldDate, FieldStatus

xfail_cli = pytest.mark.xfail(
    strict=True,
    reason="invalid rem syntax should show friendly help (not implemented yet)",
)

REM_SYNTAX_CLI_CASES = [
    pytest.param(("rem",), id="no-params"),
]

REM_PENDING_HELP_SYNTAX_CLI_CASES = [
    pytest.param(("rem", "-x"), id="unknown-flag"),
    pytest.param(("rem", "--unknown"), id="unknown-long-flag"),
    pytest.param(("rem", "31/02/2024"), id="invalid-date"),
    pytest.param(("rem", "25/12/2024"), id="full-date"),
    pytest.param(("rem", "25/12"), id="short-date"),
    pytest.param(("rem", "@"), id="empty-category"),
    pytest.param(("rem", "all", "extra"), id="all-extra"),
    pytest.param(("rem", "Shopping", "extra"), id="title-extra"),
    pytest.param(("rem", "done", "extra"), id="status-extra"),
    pytest.param(("rem", "@todo", "extra"), id="category-extra"),
    pytest.param(("REMOVE!", "extra"), id="remove-bang-extra"),
]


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


def titles(db_handler: DatabaseHandler) -> list[str]:
    return [r.title for r in db_handler.all_records()]


def rem(db_handler: DatabaseHandler, out_stream, *params: str) -> RemoveRecords:
    cmd = RemoveRecords(db_handler, out_stream.write, *params)
    cmd.execute()
    return cmd


def test_rem_no_params_raises(db_handler: DatabaseHandler, out_stream) -> None:
    with pytest.raises(CommandSyntaxError):
        rem(db_handler, out_stream)


def test_rem_by_title_removes_matching_record(
    db_handler: DatabaseHandler, out_stream
) -> None:
    db_handler.append_record(rec("Shopping"))
    db_handler.append_record(rec("Dentist"))

    rem(db_handler, out_stream, "Shopping")

    assert titles(db_handler) == ["Dentist"]


def test_rem_missing_title_prints_no_records(
    db_handler: DatabaseHandler, out_stream, capsys
) -> None:
    db_handler.append_record(rec("Shopping"))

    cmd = rem(db_handler, out_stream, "Ghost")

    assert capsys.readouterr().out == "No records found\n"
    with pytest.raises(RuntimeError, match="No task was removed, cannot `undo`"):
        cmd.undo()


def test_rem_by_category_confirms_and_lists_records(
    db_handler: DatabaseHandler, out_stream, feed_stdin, capsys
) -> None:
    db_handler.append_record(rec("Shopping", category="todo"))
    db_handler.append_record(rec("Rent", category="home"))
    feed_stdin("y\n")

    rem(db_handler, out_stream, "@todo")

    out = capsys.readouterr().out
    assert "Are you sure you want to remove these records" in out
    assert "[1] - Shopping @todo" in out
    assert titles(db_handler) == ["Rent"]


def test_rem_by_category_declined_keeps_records(
    db_handler: DatabaseHandler, out_stream, feed_stdin
) -> None:
    db_handler.append_record(rec("Shopping", category="todo"))
    feed_stdin("n\n")

    cmd = rem(db_handler, out_stream, "@todo")

    assert titles(db_handler) == ["Shopping"]
    with pytest.raises(RuntimeError, match="No task was removed, cannot `undo`"):
        cmd.undo()


def test_rem_by_category_no_matches_prints_no_records(
    db_handler: DatabaseHandler, out_stream, capsys
) -> None:
    db_handler.append_record(rec("Shopping", category="home"))

    rem(db_handler, out_stream, "@todo")

    assert capsys.readouterr().out == "No records found\n"


def test_rem_by_status_is_case_insensitive(
    db_handler: DatabaseHandler, out_stream, feed_stdin
) -> None:
    db_handler.append_record(rec("Shopping"))
    db_handler.append_record(rec("Dentist", status=RecordStatus.DONE))
    feed_stdin("yes\n")

    rem(db_handler, out_stream, "done")

    assert titles(db_handler) == ["Shopping"]


def test_rem_all_with_yes_deletes_everything(
    db_handler: DatabaseHandler, out_stream, feed_stdin, capsys
) -> None:
    db_handler.append_record(rec("Shopping"))
    db_handler.append_record(rec("Dentist"))
    feed_stdin("y\n")

    rem(db_handler, out_stream, "all")

    out = capsys.readouterr().out
    assert "Are you sure you want to remove these records" in out
    assert "[1] - Shopping" in out
    assert "[2] - Dentist" in out
    assert titles(db_handler) == []


def test_rem_all_with_no_keeps_everything(
    db_handler: DatabaseHandler, out_stream, feed_stdin
) -> None:
    db_handler.append_record(rec("Shopping"))
    feed_stdin("n\n")

    rem(db_handler, out_stream, "all")

    assert titles(db_handler) == ["Shopping"]


def test_rem_all_undo_restores_everything(
    db_handler: DatabaseHandler, out_stream, feed_stdin
) -> None:
    db_handler.append_record(rec("Shopping"))
    db_handler.append_record(rec("Dentist"))

    feed_stdin("yes\n")
    rem(db_handler, out_stream, "all").undo()

    assert sorted(titles(db_handler)) == ["Dentist", "Shopping"]


def test_rem_title_undo_restores_record(
    db_handler: DatabaseHandler, out_stream
) -> None:
    db_handler.append_record(rec("Shopping"))

    cmd = rem(db_handler, out_stream, "Shopping")
    cmd.undo()

    assert titles(db_handler) == ["Shopping"]


def test_rem_undo_without_removal_raises(
    db_handler: DatabaseHandler, out_stream
) -> None:
    cmd = RemoveRecords(db_handler, out_stream.write, "Shopping")

    with pytest.raises(RuntimeError, match="No task was removed, cannot `undo`"):
        cmd.undo()


def _add_duplicates(db_handler: DatabaseHandler) -> None:
    for month in (7, 8, 9):
        db_handler.append_record(
            rec("Shopping", user_date=datetime(2024, month, 1, tzinfo=UTC))
        )


def test_rem_duplicate_title_prompts_and_removes_selected(
    db_handler: DatabaseHandler, out_stream, feed_stdin, capsys
) -> None:
    _add_duplicates(db_handler)
    feed_stdin("1\n")

    cmd = rem(db_handler, out_stream, "Shopping")

    out = capsys.readouterr().out
    assert "[1] - Shopping - 01/07/2024" in out
    assert "[2] - Shopping - 01/08/2024" in out
    assert "[3] - Shopping - 01/09/2024" in out
    remaining = list(db_handler.all_records())
    assert [(r.title, r.user_date.date if r.user_date is not None else None) for r in remaining] == [
        ("Shopping", datetime(2024, 8, 1, tzinfo=UTC)),
        ("Shopping", datetime(2024, 9, 1, tzinfo=UTC)),
    ]

    cmd.undo()
    assert len(titles(db_handler)) == 3


@pytest.mark.parametrize(
    "answer",
    ["1 3\n", "1,3\n", "3, 1\n", "3 1 3\n"],
)
def test_rem_duplicate_title_accepts_multiple_numbers(
    db_handler: DatabaseHandler, out_stream, feed_stdin, answer: str
) -> None:
    _add_duplicates(db_handler)
    feed_stdin(answer)

    cmd = rem(db_handler, out_stream, "Shopping")

    remaining = list(db_handler.all_records())
    assert [(r.title, r.user_date.date if r.user_date is not None else None) for r in remaining] == [
        ("Shopping", datetime(2024, 8, 1, tzinfo=UTC)),
    ]

    cmd.undo()
    assert len(titles(db_handler)) == 3


def test_rem_duplicate_title_all_answer_removes_all(
    db_handler: DatabaseHandler, out_stream, feed_stdin
) -> None:
    _add_duplicates(db_handler)
    feed_stdin("-all\n")

    cmd = rem(db_handler, out_stream, "Shopping")

    assert titles(db_handler) == []
    cmd.undo()
    assert len(titles(db_handler)) == 3


@pytest.mark.parametrize("answer", ["0\n", "4\n", "abc\n", "\n"])
def test_rem_duplicate_title_invalid_selection_raises(
    db_handler: DatabaseHandler, out_stream, feed_stdin, answer: str
) -> None:
    _add_duplicates(db_handler)
    feed_stdin(answer)

    with pytest.raises(ValueError, match="range 1-3"):
        rem(db_handler, out_stream, "Shopping")

    assert len(titles(db_handler)) == 3


@pytest.mark.parametrize("args", REM_SYNTAX_CLI_CASES)
def test_rem_invalid_syntax_shows_help_and_changes_nothing(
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
    assert "rem all" in out
    assert snapshot(seeded_db) == before


@xfail_cli
@pytest.mark.parametrize("args", REM_PENDING_HELP_SYNTAX_CLI_CASES)
def test_rem_pending_invalid_syntax_shows_help_and_changes_nothing(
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

    out = capsys.readouterr().out
    assert "Invalid syntax" in out
    assert "rem all" in out
    assert snapshot(seeded_db) == before


REM_INVALID_ANSWERS = [
    pytest.param("abc\n", ValueError, id="text"),
    pytest.param("0\n", ValueError, id="zero"),
    pytest.param("4\n", ValueError, id="out-of-range"),
    pytest.param("-1\n", ValueError, id="negative"),
    pytest.param("1.5\n", ValueError, id="float"),
    pytest.param("\n", ValueError, id="empty-line"),
    pytest.param("", EOFError, id="eof"),
]


@pytest.mark.parametrize(("answer", "exc_type"), REM_INVALID_ANSWERS)
def test_rem_duplicate_invalid_selection_propagates_error(
    handler,
    db_handler: DatabaseHandler,
    feed_stdin,
    answer: str,
    exc_type: type[Exception],
) -> None:
    _add_duplicates(db_handler)
    before = snapshot(db_handler)
    feed_stdin(answer)

    with pytest.raises(exc_type), handler:
        handler.run("rem", "Shopping")

    assert snapshot(db_handler) == before


@pytest.mark.parametrize(
    "args",
    [
        pytest.param(("rem", "all"), id="rem-all"),
        pytest.param(("REMOVE!",), id="remove-bang"),
        pytest.param(("rem", "@todo"), id="rem-category"),
        pytest.param(("rem", "done"), id="rem-status"),
    ],
)
def test_confirmation_eof_propagates(
    handler,
    seeded_db: DatabaseHandler,
    feed_stdin,
    args: tuple[str, ...],
) -> None:
    before = snapshot(seeded_db)
    feed_stdin("")

    with pytest.raises(EOFError), handler:
        handler.run(*args)

    assert snapshot(seeded_db) == before
