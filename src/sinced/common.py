from __future__ import annotations

import datetime
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, runtime_checkable

from platformdirs import user_data_dir


@dataclass(frozen=True)
class Context:
    record_dir_path: Path
    spelling_distance = 2
    spelling_distance_min_word_len = 8

    @property
    def records_path(self) -> Path:
        return self.record_dir_path / "data.json"

    @property
    def history_path(self) -> Path:
        return self.record_dir_path / "history.json"

    @classmethod
    def production(cls) -> Context:
        prod_record_dir = Path(user_data_dir("Sinced"))
        prod_record_dir.mkdir(exist_ok=True)
        return cls(prod_record_dir)

    @classmethod
    def development(cls) -> Context:
        dev_record_dir = Path(__file__).parents[2] / "records"
        dev_record_dir.mkdir(parents=True, exist_ok=True)
        return cls(dev_record_dir)


_ctx: Context | None = None


def get_ctx() -> Context:
    global _ctx
    if _ctx is None:
        _ctx = build_context()
    return _ctx


def build_context() -> Context:
    is_venv = sys.prefix != sys.base_prefix
    return Context.development() if is_venv else Context.production()


@runtime_checkable
class TimeProvider(Protocol):
    def __call__(self) -> datetime.datetime: ...


def utc_now():
    return datetime.datetime.now(tz=datetime.UTC)
