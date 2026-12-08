from collections.abc import Callable
from typing import Any

from sinced.commands.command import CommandPattern
from sinced.database import DatabaseHandler
from sinced.record import RecordStatus


class LogRecords(CommandPattern):
    def __init__(
        self,
        db_handler: DatabaseHandler,
        out_stream: Callable[[str], int | Any],
        *params: str,
    ) -> None:
        super().__init__(db_handler, *params)
        self.undoable = False
        self.out_stream = out_stream

    def execute(self) -> None:
        option_str = self._params[0] if self._params else RecordStatus.ONGOING.value
        option = self._db_handler.option_of_param(option_str)
        records = self._db_handler.filter_by(option)

        records = (r.next_appearance(self._db_handler.time_provider) for r in records)
        records = sorted(records, key=lambda r: (r.user_date is None, r.user_date))
        records = [str(record) for record in records]
        records_str = "\n".join(records) if len(records) > 0 else "No records"
        self.out_stream(records_str + "\n")

    def undo(self) -> None:
        print("Cannot `undo` logging")

    @property
    def help(self) -> str:
        return """
log            # logs all
log name       # logs records with name
log -[d/w/m/y] # logs records in day/week/month/year
log @category  # logs records from category
log status     # logs records with status
"""
