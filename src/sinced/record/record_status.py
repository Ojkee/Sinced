from __future__ import annotations

from enum import Enum


class RecordStatus(Enum):
    ONGOING = "ONGOING"
    DONE = "DONE"
    CANCELED = "CANCELED"


class RecordStatusField:
    def __init__(self, status: RecordStatus = RecordStatus.ONGOING) -> None:
        self.status: RecordStatus = status

    def valid(self, raw: str) -> bool:
        return any(raw.upper() == member.value for member in RecordStatus)

    def parse(self, raw: str) -> RecordStatusField | None:
        status = raw.upper()
        for member in RecordStatus:
            if status == member.value or status == member.name:
                return RecordStatusField(member)
        return None

    def __str__(self) -> str:
        return self.status.value
