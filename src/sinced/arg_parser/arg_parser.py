from __future__ import annotations

from sinced.record.record_field import RecordField


class ArgParser:
    def __init__(self, args: list[str]) -> None:
        self._args = list(args)
        self._cursor = 0

    def first_of[T](self, field_parser: RecordField[T]) -> T | None:
        for arg in self._args:
            if field_parser.matches(arg):
                return field_parser.parse(arg)
        return None

    def next_of[T](self, field_parser: RecordField[T]) -> T | None:
        if self.empty:
            return None
        rest = self._args[self._cursor :]
        for i, arg in enumerate(rest, start=1):
            if field_parser.matches(arg):
                field = field_parser.parse(arg)
                self._cursor += i
                return field
        return None

    @property
    def empty(self) -> bool:
        return self._cursor >= len(self._args)
