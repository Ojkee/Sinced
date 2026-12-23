from collections.abc import Callable
from typing import Any

from sinced.commands.command import CommandPattern
from sinced.database import DatabaseHandler
from sinced.record import FieldCategory, Record


class LogRecords(CommandPattern):
    def __init__(
        self,
        db_handler: DatabaseHandler,
        out_stream: Callable[[str], int | Any],
        *params: str,
    ) -> None:
        super().__init__(db_handler, out_stream, *params)
        self.undoable = False

    def execute(self) -> None:
        options = [self._db_handler.option_of_param(param) for param in self._params]
        records = (
            self._db_handler.filter_by_all(*options)
            if options
            else self._db_handler.all_records()
        )
        hide_category = any(isinstance(option, FieldCategory) for option in options)

        records = (r.next_appearance(self._db_handler.time_provider) for r in records)
        records = sorted(
            records,
            key=lambda r: (
                r.user_date is None,
                r.user_date.date if r.user_date is not None else None,
            ),
        )
        records = [_format_record(record, hide_category) for record in records]
        records_str = "\n".join(records) if len(records) > 0 else "No records"
        self.out_stream(records_str + "\n")

    def undo(self) -> None:
        self.out_stream("Cannot `undo` logging")

    @property
    def help(self) -> str:
        return """
log            # logs all
log name       # logs records with name
log -[d/w/m/y] # logs records in day/week/month/year
log @category  # logs records from category
log status     # logs records with status
"""


def _format_record(record: Record, hide_category: bool) -> str:
    if not hide_category:
        return str(record)
    date = (
        record.user_date.date.strftime(" - %d/%m/%Y")
        if record.user_date is not None and record.user_date.date is not None
        else ""
    )
    return f"{record.title}{date}"
