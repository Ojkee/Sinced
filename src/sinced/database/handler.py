from __future__ import annotations

from collections.abc import Generator
from functools import singledispatchmethod
from typing import Any

from dateutil.relativedelta import relativedelta
from tinydb import Query, TinyDB

from sinced.common import TimeProvider, get_ctx, utc_now
from sinced.record import (
    FieldCategory,
    FieldDate,
    FieldStatus,
    Record,
    make_delta,
)

_db_handler: DatabaseHandler | None = None


def get_db_handler() -> DatabaseHandler:
    global _db_handler
    if _db_handler is None:
        _records_db = TinyDB(get_ctx().records_path)
        ctx = get_ctx()
        ctx.record_dir_path.mkdir(parents=True, exist_ok=True)
        _db_handler = DatabaseHandler(_records_db)
    return _db_handler


class DatabaseHandler:
    def __init__(
        self,
        database: TinyDB,
        time_now: TimeProvider | None = None,
    ) -> None:
        self._db = database
        self._now_fn = time_now if time_now is not None else utc_now

    @property
    def time_provider(self) -> TimeProvider:
        return self._now_fn

    def append_record(self, record: Record) -> None:
        self._db.insert(record.to_dict())

    def all_records(self) -> Generator[Record]:
        yield from (Record.from_dict(rec) for rec in self._db.all())

    def option_of_param(self, param: str) -> Any:
        category_parser = FieldCategory()
        date_parser = FieldDate(time_now=self._now_fn)
        status_parser = FieldStatus()
        matchers = [
            (category_parser.matches, lambda c: category_parser.parse(c)),
            (date_parser.matches, date_parser.parse),
            (status_parser.matches, lambda s: status_parser.parse(s)),
            (lambda f: f in ["-y", "-m", "-w", "-d"], lambda f: make_delta(f[1])),
        ]

        for matches, factory in matchers:
            if matches(param):
                return factory(param)
        return param

    def filter_by_all(self, *criteria: object) -> list[Record]:
        records: list[Record] = list(self.all_records())
        for crit in criteria:
            matched = self.filter_by(crit)
            records = [r for r in records if r in matched]
        return records

    @singledispatchmethod
    def filter_by(self, obj: object) -> list[Record]:
        not_impl_err = f"Log dispatch not implemented for type `{type(obj).__name__}`"
        raise NotImplementedError(not_impl_err)

    @filter_by.register
    def _(self, title: str) -> list[Record]:
        record_q = Query()
        records = self._db.search(record_q.title == title)
        return [Record.from_dict(record) for record in records]

    @filter_by.register
    def _(self, status: FieldStatus) -> list[Record]:
        category_q = Query()
        records = self._db.search(category_q.status == status.status.value)
        if records is None:
            return []

        if not isinstance(records, list):
            return [Record.from_dict(records)]

        return [Record.from_dict(rec) for rec in records]

    @filter_by.register
    def _(self, category: FieldCategory) -> list[Record]:
        category_q = Query()
        records = self._db.search(category_q.category == category.name)
        if records is None:
            return []

        if not isinstance(records, list):
            return [Record.from_dict(records)]

        return [Record.from_dict(record) for record in records]

    @filter_by.register
    def _(self, delta: relativedelta) -> list[Record]:
        next_appears = (r.next_appearance(self._now_fn) for r in self.all_records())
        lhs = self._now_fn()
        rhs = lhs + delta

        def in_time_range(r: Record) -> bool:
            return (
                r.user_date is not None
                and r.user_date.date is not None
                and lhs <= r.user_date.date <= rhs
            )

        return [appear for appear in next_appears if in_time_range(appear)]

    def drop_all(self) -> None:
        self._db.drop_tables()

    @singledispatchmethod
    def drop_by(self, obj: object) -> None:
        not_impl_err = f"Remove dispatch for type `{type(obj).__name__}`"
        raise NotImplementedError(not_impl_err)

    @drop_by.register
    def _(self, category: FieldCategory) -> None:
        category_q = Query()
        self._db.remove(category_q.category == category.name)

    @drop_by.register
    def _(self, status: FieldStatus) -> None:
        status_q = Query()
        self._db.remove(status_q.status == status.status.value)

    @drop_by.register
    def _(self, title: str) -> None:
        name_q = Query()
        self._db.remove(name_q.title == title)

    @drop_by.register
    def _(self, record: Record) -> None:
        record_dict = record.to_dict()
        for doc in self._db:
            if doc == record_dict:
                self._db.remove(doc_ids=[doc.doc_id])
                return

    def replace_record(self, old_record: Record, new_record: Record) -> None:
        old_dict = old_record.to_dict()
        for doc in self._db:
            if doc == old_dict:
                self._db.update(new_record.to_dict(), doc_ids=[doc.doc_id])
                return
