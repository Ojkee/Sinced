from collections.abc import Callable
from typing import Any

from sinced.commands.command import CommandPattern
from sinced.commands.command_error import CommandSyntaxError
from sinced.common import get_ctx
from sinced.database import DatabaseHandler
from sinced.record import CategoryField, Record, RecordSyntaxError
from sinced.record.record_error import ParsingFlagError

from .commands_util import extract_one, levenshtein


class AppendRecord(CommandPattern):
    def __init__(
        self,
        db_handler: DatabaseHandler,
        out_stream: Callable[[str], int | Any],
        *params: str,
    ) -> None:
        super().__init__(db_handler, out_stream, *params)
        self._new_record: Record | None = None

    def execute(self) -> None:
        try:
            category_param, self._params = extract_one(
                self._params, CategoryField().matches
            )
            category = (
                CategoryField().parse(category_param).name
                if category_param is not None
                else None
            )
            new_record = Record.of_params(
                *self._params,
                time_now=self._db_handler.time_provider,
            )
        except RecordSyntaxError as e:
            raise CommandSyntaxError(str(e)) from None
        except ParsingFlagError as e:
            self.out_stream(str(e))
            return

        new_record.category = category

        similar_record = self._record_with_similar_title(new_record.title)
        if similar_record is not None:
            answer = input(
                f"Found record with similar title: `{similar_record.title}`\n\tAdd anyway? [y/N]? "
            )
            add_record = answer.strip().lower() in ("y", "yes")
        else:
            add_record = True
        if add_record:
            self._db_handler.append_record(new_record)
            self._new_record = new_record

    def undo(self) -> None:
        if self._new_record is None:
            err_msg = "No task was added, cannot `undo`"
            raise RuntimeError(err_msg)

        self._db_handler.drop_by(self._new_record)

    @property
    def help(self) -> str:
        return """
add name                              # adds record 
add name @category                    # adds record that belongs to category
add name DD/MM/YYYY                   # adds record with deadline
add name DD/MM/YYYY -[d/w/m/y] number # adds recurring record, number is optional, eg. -w 8 => every 8 weeks, You can use @category
"""

    def _record_with_similar_title(self, title: str) -> Record | None:
        ctx = get_ctx()
        for record in self._db_handler.all_records():
            if record.title == title:
                return record
            if (
                len(record.title) >= ctx.spelling_distance_min_word_len
                and levenshtein(record.title, title) <= ctx.spelling_distance
            ):
                return record

        return None
