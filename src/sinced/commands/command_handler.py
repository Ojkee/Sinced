from __future__ import annotations

import pickle
from collections.abc import Callable
from pathlib import Path
from typing import Any

from sinced.commands.command import CommandPattern
from sinced.commands.command_error import CommandSyntaxError
from sinced.common import get_ctx
from sinced.database import DatabaseHandler

from .command_append import AppendRecord
from .command_log import LogRecords
from .command_modify import ModifyRecord
from .command_remove import RemoveRecords

type CommandFn = Callable[[tuple[str, ...], CommandPattern]]


class CommandHandler:
    def __init__(
        self,
        db_handler: DatabaseHandler,
        out_stream: Callable[[str], int | Any],
    ) -> None:
        self.history = _CommandHistoryManager(get_ctx().history_path, db_handler)
        self._commands: dict[str, CommandFn] = {
            "undo": lambda *args: _Undo(out_stream, self.history, *args),
            "add": lambda *args: AppendRecord(db_handler, out_stream, *args),
            "log": lambda *args: LogRecords(db_handler, out_stream, *args),
            "mod": lambda *args: ModifyRecord(db_handler, out_stream, *args),
            "rem": lambda *args: RemoveRecords(db_handler, out_stream, *args),
            "REMOVE!": lambda *_: RemoveRecords(db_handler, out_stream, "all"),
        }
        self._out_stream = out_stream

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
        return False

    def run(self, *params) -> None:
        try:
            [command_name, *rest] = params
        except ValueError:
            self._out_stream(
                f"Available commands: {self._format_commands(self._commands)}"
            )
            return

        if command_name == "help":
            self._handle_help(*rest)
            return

        command_builder = self._commands.get(command_name, None)
        if command_builder is None:
            self._out_stream(f"There is no command named `{command_name}`")
            self._out_stream(
                f"Available commands: {self._format_commands(self._commands)}"
            )
            return

        command = command_builder(*rest)
        try:
            command.execute()
        except CommandSyntaxError as e:
            self._out_stream(f"Invalid syntax: {e!s}\n{command.help}")
            return
        self.history.push(command)

    def _handle_help(self, *params) -> None:
        if len(params) == 0:
            self._out_stream(self._format_commands(self._commands))
            return

        cmd_builder = self._commands.get(params[0], None)
        if cmd_builder is None:
            self._out_stream(f"There is no command named `{params[0]}`")
            self._out_stream(
                f"Available commands: {self._format_commands(self._commands)}"
            )
            return

        self._out_stream(cmd_builder(*params[1:]).help)

    @staticmethod
    def _format_commands(commands: dict[str, Callable]) -> str:
        def fmt_cmd(cmd: str) -> str:
            return f"\n\t- {cmd}"

        return "".join(fmt_cmd(cmd) for cmd in commands)


class _CommandHistoryManager:
    def __init__(self, history_path: Path, db_handler: DatabaseHandler) -> None:
        self._history_path = history_path
        self._db_handler = db_handler

    def push(self, cmd: CommandPattern) -> None:
        if not cmd.undoable:
            return
        with open(self._history_path, "ab") as history:
            pickle.dump(cmd, history)

    def pop(self) -> CommandPattern | None:
        if not self._history_path.exists():
            return None
        cmds: list[CommandPattern] = []
        with open(self._history_path, "rb") as history:
            try:
                while True:
                    cmds.append(pickle.load(history))
            except EOFError:
                pass
        if not cmds:
            return None
        last = cmds.pop()
        with open(self._history_path, "wb") as history:
            for cmd in cmds:
                pickle.dump(cmd, history)
        last.db_handler = self._db_handler
        return last


class _Undo(CommandPattern):
    def __init__(
        self,
        out_stream: Callable[[str], int | Any],
        history: _CommandHistoryManager,
        *args: str,
    ) -> None:
        self.undoable = False
        self._history = history
        self._out_stream = out_stream
        self._args = args

    def execute(self):
        if len(self._args) > 0:
            raise CommandSyntaxError()
        cmd = self._history.pop()
        if cmd is None:
            self._out_stream("Nothing to undo")
            return
        cmd.undo()

    def undo(self) -> None:
        raise ValueError("Cannot undo the Undo")

    @property
    def help(self) -> str:
        return "Undo last command if possible (stackable), no additional arguments"
