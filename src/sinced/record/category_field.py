from __future__ import annotations

from sinced.record.record_error import RecordSyntaxError


class CategoryField:
    PREFIX = "@"

    def __init__(self, name: str | None = None) -> None:
        self._name = name

    @property
    def name(self) -> str | None:
        return self._name

    def matches(self, raw: str) -> bool:
        return raw.startswith(self.PREFIX)

    def parse(self, raw: str) -> CategoryField:
        name = self._trim(raw)
        if not name:
            raise RecordSyntaxError("no category name provided")
        return CategoryField(name)

    @classmethod
    def _trim(cls, data: str) -> str:
        return data.lstrip(cls.PREFIX)

    def __str__(self) -> str:
        if self._name is None:
            return "None"
        return f"{self.PREFIX}{self._name}"
