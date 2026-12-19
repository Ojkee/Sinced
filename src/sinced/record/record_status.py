from __future__ import annotations

from enum import Enum


class RecordStatus(Enum):
    ONGOING = "ONGOING"
    DONE = "DONE"
    CANCELED = "CANCELED"

    @classmethod
    def valid(cls, status: str) -> bool:
        return any(status.upper() == member.value for member in cls)

    @classmethod
    def from_str(cls, status: str) -> RecordStatus:
        status = status.upper()
        for member in cls:
            if status == member.value or status == member.name:
                return member
        raise ValueError(f"{status!r} is not a valid RecordStatus")

    def __str__(self) -> str:
        return self.value
