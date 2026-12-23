from collections.abc import Callable
from dataclasses import replace
from datetime import datetime
from functools import singledispatchmethod
from typing import Any

from sinced.commands.command import CommandPattern
from sinced.commands.command_error import CommandSyntaxError
from sinced.commands.commands_util import print_and_pick
from sinced.database import DatabaseHandler
from sinced.record import Record, RecordCategory, RecordStatusField


class ModifyRecord(CommandPattern):
    def __init__(
        self,
        db_handler: DatabaseHandler,
        out_stream: Callable[[str], int | Any],
        *params: str,
    ) -> None:
        super().__init__(db_handler, out_stream, *params)
        self._old_record: Record | None = None
        self._new_record: Record | None = None

    def execute(self) -> None:
        match self._params:
            case [title, option_param, *_]:
                option = self._db_handler.option_of_param(option_param)
                records = self._db_handler.filter_by(title)
            case _:
                raise CommandSyntaxError()

        match records:
            case []:
                self.out_stream("No records found")
            case [record]:
                self._save_replace(record, option)
            case _:
                record = print_and_pick(records)
                self._save_replace(record, option)

    def undo(self) -> None:
        if self._old_record is None or self._new_record is None:
            raise ValueError(
                f"No task was modified, cannot `undo` "
                f"({self._old_record=}, {self._new_record=})"
            )

        self._db_handler.replace_record(self._new_record, self._old_record)

    @property
    def help(self) -> str:
        return """
mod name new_name   # modifies name
mod name @category  # modifies category
mod name DD/MM/YYYY # modifies deadline
mod name status     # modifies status
"""

    def _save_replace(self, old: Record, option: Any) -> None:
        self._old_record = old
        self._new_record = self._modify_old(option, self._old_record)
        self._db_handler.replace_record(old, self._new_record)

    @singledispatchmethod
    def _modify_old(self, option: Any, record: Record) -> Record:
        _ = record, option
        raise ValueError(f"Unsupported modification: {type(option)}")

    @_modify_old.register
    def _(self, option: RecordStatusField, record: Record) -> Record:
        return replace(record, status=option.status)

    @_modify_old.register
    def _(self, option: RecordCategory, record: Record) -> Record:
        return replace(record, category=option.value)

    @_modify_old.register
    def _(self, option: str, record: Record) -> Record:
        return replace(record, title=option)

    @_modify_old.register
    def _(self, option: datetime, record: Record) -> Record:
        return replace(record, user_date=option)
