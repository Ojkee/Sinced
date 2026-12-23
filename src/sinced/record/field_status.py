from __future__ import annotations

from enum import Enum


class RecordStatus(Enum):
    ONGOING = "ONGOING"
    DONE = "DONE"
    CANCELED = "CANCELED"


class FieldStatus:
    def __init__(self, status: RecordStatus = RecordStatus.ONGOING) -> None:
        self.status: RecordStatus = status

    def matches(self, raw: str) -> bool:
        return any(raw.upper() == member.value for member in RecordStatus)

    @classmethod
    def parse(cls, raw: str) -> FieldStatus | None:
        status = raw.upper()
        for member in RecordStatus:
            if status == member.value or status == member.name:
                return cls(member)
        return None

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, FieldStatus):
            return NotImplemented
        return self.status == other.status

    def __str__(self) -> str:
        return self.status.value
