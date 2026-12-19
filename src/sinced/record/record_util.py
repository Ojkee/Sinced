import json
from collections.abc import Callable

from dateutil.relativedelta import relativedelta


def make_delta(flag: str, n: int = 1) -> relativedelta:
    match flag:
        case "y":
            return relativedelta(years=n)
        case "m":
            return relativedelta(months=n)
        case "w":
            return relativedelta(weeks=n)
        case "d":
            return relativedelta(days=n)
        case _:
            raise ValueError(f"Invalid flag: {flag}, pick from y/m/w/d")


def field_of_string[T](field: str, ctor: Callable[[str], T]) -> T | None:
    try:
        return ctor(field)
    except (TypeError, ValueError):
        return None


def rd_to_dict(rd: relativedelta) -> dict[str, int]:
    return {
        "years": rd.years,
        "months": rd.months,
        "weeks": rd.weeks,
        "days": rd.days,
    }


def relativedelta_of_string(field: str) -> relativedelta | None:
    try:
        return relativedelta(**json.loads(field))
    except json.JSONDecodeError:
        return None


def string_of_delta(delta: relativedelta) -> str:
    return json.dumps(rd_to_dict(delta))
