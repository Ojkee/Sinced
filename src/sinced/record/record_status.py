from __future__ import annotations

from enum import Enum


class RecordStatus(Enum):
    ONGOING = "ONGOING"
    DONE = "DONE"
    CANCELED = "CANCELED"


class RecordStatusField:
    def __init__(self, status: RecordStatus) -> None:
        self.status: RecordStatus = status

    @classmethod
    def valid(cls, raw: str) -> bool:
        return any(raw.upper() == member.value for member in RecordStatus)

    @classmethod
    def parse(cls, raw: str) -> RecordStatusField:
        status = raw.upper()
        for member in RecordStatus:
            if status == member.value or status == member.name:
                return cls(member)
        raise ValueError(f"{status!r} is not a valid RecordStatus")

    def __str__(self) -> str:
        return self.status.value
