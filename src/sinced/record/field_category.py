from __future__ import annotations

from sinced.record.record_error import RecordSyntaxError


class FieldCategory:
    PREFIX = "@"

    def __init__(self, name: str | None = None) -> None:
        self._name = name

    @property
    def name(self) -> str | None:
        return self._name

    def matches(self, raw: str) -> bool:
        return raw.startswith(self.PREFIX)

    def parse(self, raw: str) -> FieldCategory:
        name = self._trim(raw)
        if not name:
            raise RecordSyntaxError("no category name provided")
        return FieldCategory(name)

    @classmethod
    def _trim(cls, data: str) -> str:
        return data.lstrip(cls.PREFIX)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, FieldCategory):
            return NotImplemented
        return self._name == other._name

    def __str__(self) -> str:
        return f"{self.PREFIX}{self._name}" if self._name is not None else "None"
