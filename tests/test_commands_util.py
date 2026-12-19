import pytest

from sinced.commands.commands_util import (
    format_records,
    parse_selection,
    print_and_pick,
)


def test_format_records_numbers_from_one() -> None:
    assert format_records(["A", "B"]) == "[1] - A\n[2] - B"


def test_print_and_pick_uses_one_based_index(feed_stdin, capsys) -> None:
    feed_stdin("2\n")

    result = print_and_pick(["A", "B"])

    assert result == "B"
    out = capsys.readouterr().out
    assert "[1] - A" in out
    assert "[2] - B" in out


def test_print_and_pick_zero_is_out_of_range(feed_stdin) -> None:
    feed_stdin("0\n")

    with pytest.raises(ValueError, match="range 1-2"):
        print_and_pick(["A", "B"])


@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        ("1\n", [1]),
        ("1 3\n", [1, 3]),
        ("1,3\n", [1, 3]),
        ("3, 1\n", [1, 3]),
        ("3 1 3\n", [1, 3]),
        ("-all\n", [1, 2, 3]),
        (" -ALL \n", [1, 2, 3]),
    ],
)
def test_parse_selection(answer: str, expected: list[int]) -> None:
    assert parse_selection(answer, 3) == expected


@pytest.mark.parametrize("answer", ["\n", "0\n", "4\n", "abc\n"])
def test_parse_selection_invalid_raises(answer: str) -> None:
    with pytest.raises(ValueError, match="range 1-3"):
        parse_selection(answer, 3)
