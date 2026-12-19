import re
from collections.abc import Callable, Iterable
from functools import cache


def extract_one[T](
    params: Iterable[T],
    predicate: Callable[[T], bool],
) -> tuple[T | None, list[T]]:
    rest: list[T] = []
    one: T | None = None
    for param in params:
        if one is None and predicate(param):
            one = param
        else:
            rest.append(param)

    return one, rest


def format_records[T](records: Iterable[T]) -> str:
    return "\n".join(
        f"[{index}] - {record}" for index, record in enumerate(records, start=1)
    )


def parse_selection(answer: str, count: int) -> list[int]:
    text = answer.strip()
    if text.lower() == "-all":
        return list(range(1, count + 1))

    parts = [part for part in re.split(r"[\s,]+", text) if part]
    if not parts:
        raise ValueError(
            f"Enter numbers in range 1-{count} separated by space/comma, or -all"
        )
    try:
        indices = [int(part) for part in parts]
    except ValueError:
        raise ValueError(
            f"Enter numbers in range 1-{count} separated by space/comma, or -all"
        ) from None
    if any(index < 1 or index > count for index in indices):
        raise ValueError(
            f"Enter numbers in range 1-{count} separated by space/comma, or -all"
        )
    return sorted(set(indices))


def print_and_pick[T](iter: Iterable[T]) -> T:
    items = list(iter)
    for index, item in enumerate(items, start=1):
        print(f"[{index}] - {item}")
    x = int(input("pick one (enter number): "))
    if not (1 <= x <= len(items)):
        raise ValueError(f"Enter value in range 1-{len(items)}")
    return items[x - 1]


@cache
def levenshtein(a: str, b: str) -> int:
    if len(b) == 0:
        return len(a)
    if len(a) == 0:
        return len(b)
    if a[0] == b[0]:
        return levenshtein(a[1:], b[1:])

    return 1 + min(
        levenshtein(a[1:], b),
        levenshtein(a, b[1:]),
        levenshtein(a[1:], b[1:]),
    )
