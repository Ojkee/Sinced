from collections.abc import Callable
from typing import Any

from sinced.commands.command import CommandPattern
from sinced.commands.command_error import CommandSyntaxError
from sinced.commands.commands_util import format_records, parse_selection
from sinced.database import DatabaseHandler
from sinced.record import Record


class RemoveRecords(CommandPattern):
    def __init__(
        self,
        db_handler: DatabaseHandler,
        out_stream: Callable[[str], int | Any],
        *params: str,
    ) -> None:
        self._records: list[Record] | None = None
        super().__init__(db_handler, out_stream, *params)

    def execute(self) -> None:
        match self._params:
            case []:
                raise CommandSyntaxError()
            case ["all"]:
                records = list(self._db_handler.all_records())
                self._remove_with_confirmation(records)
            case [param, *_]:
                option = self._db_handler.option_of_param(param)
                records = self._db_handler.filter_by(option)
                if not records:
                    print("No records found")
                    return
                if isinstance(option, str):
                    if len(records) == 1:
                        self._remove(records)
                    else:
                        self._ask_and_remove(records)
                else:
                    self._remove_with_confirmation(records)

    def undo(self) -> None:
        if self._records is None:
            err_msg = "No task was removed, cannot `undo`"
            raise RuntimeError(err_msg)
        for record in self._records:
            self._db_handler.append_record(record)

    @property
    def help(self) -> str:
        return """
REMOVE!       # removes all
rem all       # removes all
rem name      # removes by name
rem @category # removes all from category
rem status    # removes all by status
"""

    def _remove_with_confirmation(self, records: list[Record]) -> None:
        if not records:
            print("No records found")
            return
        listing = format_records(records)
        answer = input(
            "Are you sure you want to remove these records:\n" f"{listing}\n[y/N]? "
        )
        if answer.strip().lower() in ("y", "yes"):
            self._remove(records)

    def _ask_and_remove(self, records: list[Record]) -> None:
        listing = format_records(records)
        answer = input(
            "Multiple records found:\n"
            f"{listing}\n"
            "Which records to remove? "
            "(numbers separated by space/comma, or -all): "
        )
        indices = parse_selection(answer, len(records))
        selected = [records[index - 1] for index in indices]
        self._remove(selected)

    def _remove(self, records: list[Record]) -> None:
        self._records = list(records)
        for record in self._records:
            self._db_handler.drop_by(record)
