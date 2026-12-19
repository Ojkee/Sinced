from pathlib import Path

import pytest
from conftest import (
    FROZEN_NOW,
    HELP_MARKERS,
    PROMPT_MARKERS,
    assert_friendly,
    snapshot,
)

import sinced.common
from sinced.commands.command_handler import CommandHandler
from sinced.common import Context
from sinced.database import DatabaseHandler
from sinced.record import Record

xfail_cli = pytest.mark.xfail(
    strict=True,
    reason="planned: invalid CLI input should show friendly help",
)


UNDO_AFTER_NOOP_CASES = [
    pytest.param(
        [("add", "Shopping")],
        "n\n",
        id="undo-after-declined-add",
    ),
    pytest.param(
        [("rem", "all")],
        "n\n",
        id="undo-after-declined-rem-all",
    ),
    pytest.param(
        [("rem", "Ghost")],
        "",
        id="undo-after-rem-missing-record",
    ),
    pytest.param(
        [("mod", "Ghost", "Renamed")],
        "",
        id="undo-after-mod-missing-record",
    ),
]


def rec(title: str, **kwargs) -> Record:
    return Record(title, date_created=FROZEN_NOW, **kwargs)


@pytest.fixture
def handler(db_handler: DatabaseHandler, tmp_path: Path):
    old_ctx = sinced.common._ctx
    sinced.common._ctx = Context(tmp_path)
    try:
        yield CommandHandler(db_handler)
    finally:
        sinced.common._ctx = old_ctx


def test_run_without_params_lists_available_commands(handler, capsys) -> None:
    handler.run()

    assert capsys.readouterr().out == (
        "Available commands: "
        "\n\t- undo\n\t- add\n\t- log\n\t- mod\n\t- rem\n\t- REMOVE!\n"
    )


def test_run_unknown_command(handler, capsys) -> None:
    handler.run("fly")

    out = capsys.readouterr().out
    assert "There is no command named `fly`" in out
    assert "Available commands:" in out


def test_help_lists_available_commands(handler, capsys) -> None:
    handler.run("help")

    assert capsys.readouterr().out == (
        "\n\t- undo\n\t- add\n\t- log\n\t- mod\n\t- rem\n\t- REMOVE!\n"
    )


def test_help_known_command_prints_help(handler, capsys) -> None:
    handler.run("help", "add")

    assert "add name DD/MM/YYYY" in capsys.readouterr().out


def test_help_unknown_command(handler, capsys) -> None:
    handler.run("help", "nope")

    out = capsys.readouterr().out
    assert "There is no command named `nope`" in out
    assert "Available commands:" in out


def test_help_rem_documents_rem_all(handler, capsys) -> None:
    handler.run("help", "rem")

    out = capsys.readouterr().out
    assert "rem all" in out


def test_help_mod_documents_status_with_title(handler, capsys) -> None:
    handler.run("help", "mod")

    out = capsys.readouterr().out
    assert "mod name status" in out
    assert "mod status" not in out


def test_run_add_appends_record(handler, db_handler) -> None:
    handler.run("add", "Shopping")

    assert [r.title for r in db_handler.all_records()] == ["Shopping"]


def test_run_add_writes_undo_history(handler, db_handler, tmp_path) -> None:
    handler.run("add", "Shopping")

    assert (tmp_path / "history.json").exists()


def test_run_undo_reverses_add(handler, db_handler) -> None:
    handler.run("add", "Shopping")
    handler.run("undo")

    assert list(db_handler.all_records()) == []


def test_run_undo_is_stackable(handler, db_handler) -> None:
    handler.run("add", "Shopping")
    handler.run("add", "Dentist")

    handler.run("undo")
    assert [r.title for r in db_handler.all_records()] == ["Shopping"]

    handler.run("undo")
    assert list(db_handler.all_records()) == []


def test_run_remove_all_deletes_records(handler, db_handler, feed_stdin) -> None:
    db_handler.append_record(rec("Shopping"))
    feed_stdin("y\n")

    handler.run("REMOVE!")

    assert list(db_handler.all_records()) == []


def test_run_undo_restores_removed_all(handler, db_handler, feed_stdin) -> None:
    db_handler.append_record(rec("Shopping"))
    feed_stdin("y\n")
    handler.run("REMOVE!")
    handler.run("undo")

    assert [r.title for r in db_handler.all_records()] == ["Shopping"]


def test_run_log_with_empty_db_prints_no_records(handler, capsys) -> None:
    handler.run("log")

    assert capsys.readouterr().out == "No records\n"


def test_context_manager_swallows_not_implemented_error(handler, capsys) -> None:
    with handler:
        raise NotImplementedError("not implemented yet")

    assert "not implemented yet" in capsys.readouterr().out


def test_context_manager_propagates_other_errors(handler) -> None:
    with pytest.raises(KeyError), handler:
        raise KeyError("boom")


def test_undo_on_empty_history_prints_friendly_message(handler, capsys) -> None:
    handler.run("undo")

    assert capsys.readouterr().out == "Nothing to undo\n"


def test_undo_twice_prints_nothing_to_undo(handler, db_handler, capsys) -> None:
    handler.run("add", "Shopping")
    handler.run("undo")
    capsys.readouterr()

    handler.run("undo")

    assert capsys.readouterr().out == "Nothing to undo\n"


@pytest.mark.parametrize(
    "args",
    [
        pytest.param(("help",), id="help-no-params"),
        pytest.param(("help", "add"), id="help-known-command"),
        pytest.param(("help", "unknown"), id="help-unknown-command"),
        pytest.param(("help", "add", "extra"), id="help-extra-param"),
    ],
)
def test_help_command_always_prints_help_without_traceback(
    handler,
    seeded_db: DatabaseHandler,
    capsys,
    args: tuple[str, ...],
) -> None:
    before = snapshot(seeded_db)

    with handler:
        handler.run(*args)

    out = capsys.readouterr().out
    assert out.strip()
    assert "traceback" not in out.lower()
    assert snapshot(seeded_db) == before


@xfail_cli
@pytest.mark.parametrize(
    "args",
    [
        pytest.param(("undo", "extra"), id="undo-extra-param"),
        pytest.param(("undo", "-h"), id="undo-unknown-flag"),
    ],
)
def test_undo_invalid_cli_input_shows_help_and_changes_nothing(
    handler,
    seeded_db: DatabaseHandler,
    capsys,
    args: tuple[str, ...],
) -> None:
    before = snapshot(seeded_db)

    with handler:
        handler.run(*args)

    assert_friendly(capsys.readouterr().out, HELP_MARKERS)
    assert snapshot(seeded_db) == before


@xfail_cli
@pytest.mark.parametrize(("commands", "stdin"), UNDO_AFTER_NOOP_CASES)
def test_undo_after_noop_command_shows_friendly_feedback(
    handler,
    seeded_db: DatabaseHandler,
    feed_stdin,
    capsys,
    commands: list[tuple[str, ...]],
    stdin: str,
) -> None:
    before = snapshot(seeded_db)
    feed_stdin(stdin)

    with handler:
        for args in commands:
            handler.run(*args)
        handler.run("undo")

    assert_friendly(capsys.readouterr().out, PROMPT_MARKERS)
    assert snapshot(seeded_db) == before
