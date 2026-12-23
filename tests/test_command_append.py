from datetime import UTC, datetime

import pytest
from conftest import FROZEN_NOW, TimeProviderStub, snapshot
from dateutil.relativedelta import relativedelta

from sinced.commands.command_append import AppendRecord
from sinced.commands.command_error import CommandSyntaxError
from sinced.database import DatabaseHandler
from sinced.record import FieldCategory, FieldDate, FieldStatus, Record, RecordStatus

xfail_features = pytest.mark.xfail(
    strict=True,
    reason="planned recurring features are not implemented yet",
)


def only_record(db_handler: DatabaseHandler) -> Record:
    records = list(db_handler.all_records())
    assert len(records) == 1
    return records[0]


ADD_SYNTAX_CLI_CASES = [
    pytest.param(("add",), id="no-params"),
    pytest.param(("add", "@todo"), id="category-only"),
    pytest.param(("add", "X", "-w", "abc"), id="bad-count"),
    pytest.param(("add", "X", "-w", "0"), id="zero-count"),
    pytest.param(("add", "X", "-m", "2", "extra"), id="recurring-extra"),
    pytest.param(("add", "X", "25/12/2024", "extra"), id="unexpected-positional"),
    pytest.param(
        ("add", "X", "25/12/2024", "-w", "1", "extra"),
        id="too-many-params",
    ),
    pytest.param(("add", "X", "-x"), id="unknown-short-flag"),
    pytest.param(("add", "X", "31/02/2024"), id="invalid-date"),
    pytest.param(("add", "X", "2024-12-25"), id="wrong-date-format"),
    pytest.param(("add", "X", "@a", "@b"), id="multiple-categories"),
]

ADD_PENDING_HELP_SYNTAX_CLI_CASES = [
    pytest.param(("add", "-m"), id="flag-only"),
    pytest.param(("add", "X", "@"), id="empty-category"),
]

ADD_VALUE_ERROR_CLI_CASES = [
    pytest.param(("add", "X", "-w", "-1"), id="negative-count"),
    pytest.param(("add", "X", "25/12/2024", "-x"), id="invalid-flag"),
    pytest.param(("add", "X", "25/12/2024", "--w"), id="double-dash-flag"),
]

ADD_PARSING_FLAG_ERROR_CLI_CASES = [
    pytest.param(
        ("add", "X", "25/12/2024", "-w", "abc"),
        "abc",
        id="date-bad-count",
    ),
    pytest.param(
        ("add", "X", "25/12/2024", "-w", "0"),
        "0",
        id="date-zero-count",
    ),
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


def test_append_by_title(db_handler: DatabaseHandler, out_stream) -> None:
    AppendRecord(db_handler, out_stream.write, "Shopping").execute()

    assert titles(db_handler) == ["Shopping"]


def test_append_sets_frozen_creation_date(
    db_handler: DatabaseHandler, out_stream
) -> None:
    AppendRecord(db_handler, out_stream.write, "Shopping").execute()

    assert next(iter(db_handler.all_records())).date_created == FROZEN_NOW


def test_append_with_category(db_handler: DatabaseHandler, out_stream) -> None:
    AppendRecord(db_handler, out_stream.write, "@todo", "Shopping").execute()

    assert next(iter(db_handler.all_records())).category.name == "todo"


def test_append_with_deadline(db_handler: DatabaseHandler, out_stream) -> None:
    AppendRecord(db_handler, out_stream.write, "Pay rent", "25/12/2024").execute()

    record = next(iter(db_handler.all_records()))
    assert record.user_date.date == datetime(2024, 12, 25, tzinfo=UTC)


def test_append_recurring_monthly(db_handler: DatabaseHandler, out_stream) -> None:
    AppendRecord(db_handler, out_stream.write, "Pay rent", "25/12/2024", "-m").execute()

    record = next(iter(db_handler.all_records()))
    assert record.recurring_delta == relativedelta(months=1)


def test_append_recurring_with_count(db_handler: DatabaseHandler, out_stream) -> None:
    AppendRecord(
        db_handler, out_stream.write, "Pay rent", "25/12/2024", "-m", "2"
    ).execute()

    record = next(iter(db_handler.all_records()))
    assert record.recurring_delta == relativedelta(months=2)


def test_append_recurring_bad_count_prints_error(
    db_handler: DatabaseHandler,
    out_stream,
) -> None:
    AppendRecord(
        db_handler, out_stream.write, "Pay rent", "25/12/2024", "-w", "abc"
    ).execute()

    out = out_stream.getvalue()
    assert "Value after abc" in out
    assert "number" in out
    assert titles(db_handler) == []


@pytest.mark.parametrize("count", ["0", "-1"])
def test_append_recurring_count_must_be_positive(
    db_handler: DatabaseHandler, out_stream, count: str
) -> None:
    AppendRecord(
        db_handler, out_stream.write, "Pay rent", "25/12/2024", "-w", count
    ).execute()

    out = out_stream.getvalue()
    assert f"Value after {count}" in out
    assert "number" in out
    assert titles(db_handler) == []


def test_append_recurring_invalid_flag_raises(
    db_handler: DatabaseHandler, out_stream
) -> None:
    with pytest.raises(ValueError, match="Invalid flag: x"):
        AppendRecord(
            db_handler, out_stream.write, "Pay rent", "25/12/2024", "-x"
        ).execute()


def test_duplicate_title_prompts_and_decline(
    db_handler: DatabaseHandler,
    out_stream,
    feed_stdin,
    capsys,
) -> None:
    db_handler.append_record(rec("Shopping"))
    feed_stdin("n\n")

    AppendRecord(db_handler, out_stream.write, "Shopping").execute()

    captured = capsys.readouterr()
    assert "Found record with similar title: `Shopping`" in captured.out
    assert titles(db_handler) == ["Shopping"]


def test_duplicate_title_accept_adds_copy(
    db_handler: DatabaseHandler,
    out_stream,
    feed_stdin,
) -> None:
    db_handler.append_record(rec("Shopping"))
    feed_stdin("y\n")

    AppendRecord(db_handler, out_stream.write, "Shopping").execute()

    assert sorted(titles(db_handler)) == ["Shopping", "Shopping"]


def test_duplicate_title_accept_is_case_insensitive(
    db_handler: DatabaseHandler,
    out_stream,
    feed_stdin,
) -> None:
    db_handler.append_record(rec("Shopping"))
    feed_stdin("Y\n")

    AppendRecord(db_handler, out_stream.write, "Shopping").execute()

    assert sorted(titles(db_handler)) == ["Shopping", "Shopping"]


def test_similar_title_at_min_length_prompts(
    db_handler: DatabaseHandler,
    out_stream,
    feed_stdin,
    capsys,
) -> None:
    db_handler.append_record(rec("Shopping"))
    feed_stdin("n\n")

    AppendRecord(db_handler, out_stream.write, "Shoppin").execute()

    assert "Found record with similar title: `Shopping`" in capsys.readouterr().out
    assert titles(db_handler) == ["Shopping"]


def test_undo_removes_appended_record(db_handler: DatabaseHandler, out_stream) -> None:
    cmd = AppendRecord(db_handler, out_stream.write, "Shopping")
    cmd.execute()

    cmd.undo()

    assert titles(db_handler) == []


def test_undo_after_accepted_duplicate_keeps_original(
    db_handler: DatabaseHandler,
    out_stream,
    feed_stdin,
) -> None:
    db_handler.append_record(rec("Shopping"))
    feed_stdin("y\n")
    cmd = AppendRecord(db_handler, out_stream.write, "Shopping")
    cmd.execute()
    assert titles(db_handler) == ["Shopping", "Shopping"]

    cmd.undo()

    assert titles(db_handler) == ["Shopping"]


def test_undo_without_add_raises(db_handler: DatabaseHandler, out_stream) -> None:
    cmd = AppendRecord(db_handler, out_stream.write, "Shopping")

    with pytest.raises(RuntimeError, match="No task was added"):
        cmd.undo()


def test_append_ddmmyyyy_in_4param_recurring(
    db_handler: DatabaseHandler,
    out_stream,
) -> None:
    AppendRecord(
        db_handler, out_stream.write, "Pay rent", "25/12/2024", "-m", "1"
    ).execute()

    record = next(iter(db_handler.all_records()))
    assert record.user_date.date == datetime(2024, 12, 25, tzinfo=UTC)
    assert record.recurring_delta == relativedelta(months=1)


def test_undo_after_declined_duplicate_is_not_possible(
    db_handler: DatabaseHandler,
    out_stream,
    feed_stdin,
) -> None:
    db_handler.append_record(rec("Shopping"))
    cmd = AppendRecord(db_handler, out_stream.write, "Shopping")
    feed_stdin("n\n")
    cmd.execute()

    with pytest.raises(RuntimeError, match="No task was added"):
        cmd.undo()


def test_incomplete_add_raises_command_syntax_error(
    db_handler: DatabaseHandler,
    out_stream,
) -> None:
    with pytest.raises(CommandSyntaxError):
        AppendRecord(db_handler, out_stream.write, "@category").execute()

    assert titles(db_handler) == []


def test_time_provider_stub_is_passed_through(
    db_handler: DatabaseHandler,
    out_stream,
    time_stub: TimeProviderStub,
) -> None:
    AppendRecord(db_handler, out_stream.write, "Shopping").execute()

    assert db_handler.time_provider is time_stub


@xfail_features
@pytest.mark.parametrize(
    ("flag", "expected_delta"),
    [
        ("-d", relativedelta(days=1)),
        ("-w", relativedelta(weeks=1)),
        ("-m", relativedelta(months=1)),
        ("-y", relativedelta(years=1)),
    ],
)
def test_add_recurring_only_anchors_to_creation_date(
    db_handler: DatabaseHandler,
    out_stream,
    flag: str,
    expected_delta: relativedelta,
) -> None:
    AppendRecord(db_handler, out_stream.write, "Pay rent", flag).execute()

    record = only_record(db_handler)
    assert record.title == "Pay rent"
    assert record.user_date.date == FROZEN_NOW
    assert record.date_created == FROZEN_NOW
    assert record.recurring_delta == expected_delta


@xfail_features
def test_add_recurring_only_with_count(db_handler: DatabaseHandler, out_stream) -> None:
    AppendRecord(db_handler, out_stream.write, "Pay rent", "-w", "2").execute()

    record = only_record(db_handler)
    assert record.user_date.date == FROZEN_NOW
    assert record.recurring_delta == relativedelta(weeks=2)


@xfail_features
@pytest.mark.parametrize(
    "params",
    [
        ("Pay rent", "@bills", "-m"),
        ("@bills", "Pay rent", "-m"),
        ("Pay rent", "-m", "@bills"),
    ],
)
def test_add_recurring_only_with_category(
    db_handler: DatabaseHandler,
    out_stream,
    params: tuple[str, ...],
) -> None:
    AppendRecord(db_handler, out_stream.write, *params).execute()

    record = only_record(db_handler)
    assert record.title == "Pay rent"
    assert record.category.name == "bills"
    assert record.user_date.date == FROZEN_NOW
    assert record.recurring_delta == relativedelta(months=1)


@xfail_features
def test_add_recurring_only_with_category_and_count(
    db_handler: DatabaseHandler,
    out_stream,
) -> None:
    AppendRecord(
        db_handler, out_stream.write, "@bills", "Pay rent", "-w", "2"
    ).execute()

    record = only_record(db_handler)
    assert record.title == "Pay rent"
    assert record.category.name == "bills"
    assert record.user_date.date == FROZEN_NOW
    assert record.recurring_delta == relativedelta(weeks=2)


def test_add_recurring_only_without_title_is_rejected(
    db_handler: DatabaseHandler,
    out_stream,
) -> None:
    with pytest.raises(CommandSyntaxError):
        AppendRecord(db_handler, out_stream.write, "-m").execute()

    assert list(db_handler.all_records()) == []


@xfail_features
@pytest.mark.parametrize(
    ("flag", "value"),
    [
        ("-m", "abc"),
        ("-w", "1.5"),
        ("-d", "0"),
        ("-y", "-1"),
    ],
)
def test_add_recurring_only_rejects_invalid_count(
    db_handler: DatabaseHandler,
    out_stream,
    flag: str,
    value: str,
) -> None:
    AppendRecord(db_handler, out_stream.write, "Pay rent", flag, value).execute()

    message = out_stream.getvalue().lower()
    assert "needs to be a" in message
    assert "number" in message
    if value in ("0", "-1"):
        assert "positive" in message
    assert list(db_handler.all_records()) == []


@xfail_features
@pytest.mark.parametrize("flag", ["-x", "-z"])
def test_add_recurring_only_rejects_unknown_flag(
    db_handler: DatabaseHandler,
    out_stream,
    flag: str,
) -> None:
    with pytest.raises(ValueError) as exc_info:
        AppendRecord(db_handler, out_stream.write, "Pay rent", flag).execute()

    message = str(exc_info.value).lower()
    assert "flag" in message
    assert flag[1:] in message
    assert list(db_handler.all_records()) == []


@xfail_features
def test_add_recurring_only_with_category_rejects_invalid_count(
    db_handler: DatabaseHandler,
    out_stream,
) -> None:
    AppendRecord(
        db_handler, out_stream.write, "Pay rent", "@bills", "-w", "abc"
    ).execute()

    message = out_stream.getvalue().lower()
    assert "needs to be a" in message
    assert "number" in message
    assert list(db_handler.all_records()) == []


@pytest.mark.parametrize("args", ADD_SYNTAX_CLI_CASES)
def test_add_invalid_syntax_shows_help_and_changes_nothing(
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
    assert "add name" in out
    assert snapshot(seeded_db) == before


@pytest.mark.parametrize("args", ADD_PENDING_HELP_SYNTAX_CLI_CASES)
def test_add_pending_invalid_syntax_shows_help_and_changes_nothing(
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
    assert "add name" in out
    assert snapshot(seeded_db) == before


@pytest.mark.parametrize("args", ADD_VALUE_ERROR_CLI_CASES)
def test_add_invalid_value_propagates_error_and_changes_nothing(
    handler,
    seeded_db: DatabaseHandler,
    args: tuple[str, ...],
) -> None:
    before = snapshot(seeded_db)

    with pytest.raises(ValueError), handler:
        handler.run(*args)

    assert snapshot(seeded_db) == before


@pytest.mark.parametrize(("args", "bad_count"), ADD_PARSING_FLAG_ERROR_CLI_CASES)
def test_add_invalid_recurring_count_prints_error_and_changes_nothing(
    handler,
    seeded_db: DatabaseHandler,
    capsys,
    args: tuple[str, ...],
    bad_count: str,
) -> None:
    before = snapshot(seeded_db)

    with handler:
        handler.run(*args)

    out = capsys.readouterr().out.lower()
    assert f"value after {bad_count}" in out
    assert "number" in out
    assert snapshot(seeded_db) == before


def test_add_duplicate_prompt_eof_propagates(
    handler,
    seeded_db: DatabaseHandler,
    feed_stdin,
) -> None:
    before = snapshot(seeded_db)
    feed_stdin("")

    with pytest.raises(EOFError), handler:
        handler.run("add", "Shopping")

    assert snapshot(seeded_db) == before
