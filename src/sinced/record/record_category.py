from sinced.record.record_error import RecordSyntaxError


class RecordCategory:
    PREFIX = "@"

    def __init__(self, category: str | None) -> None:
        self._value = category

    @property
    def value(self) -> str | None:
        return RecordCategory._trim(self._value) if self._value is not None else None

    @classmethod
    def _trim(cls, data: str) -> str:
        return data.lstrip(cls.PREFIX)

    @classmethod
    def valid(cls, category: str) -> bool:
        if not category.startswith(cls.PREFIX):
            return False
        if len(category) <= 1:
            raise RecordSyntaxError("no category name provided")
        return True

    def __str__(self) -> str:
        if self.value is None:
            return "None"
        return self.value
