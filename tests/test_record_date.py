from datetime import UTC, datetime

import pytest

from sinced.record import RecordDate


@pytest.mark.parametrize(
    ("date_str", "now", "expected"),
    [
        # Short dates
        ("15/03", datetime(2025, 1, 1, tzinfo=UTC), datetime(2025, 3, 15, tzinfo=UTC)),
        ("15/03", datetime(2025, 3, 15, tzinfo=UTC), datetime(2025, 3, 15, tzinfo=UTC)),
        ("15/03", datetime(2025, 3, 16, tzinfo=UTC), datetime(2026, 3, 15, tzinfo=UTC)),
        ("01/01", datetime(2025, 12, 31, tzinfo=UTC), datetime(2026, 1, 1, tzinfo=UTC)),
        # Leap years
        ("29/02", datetime(2024, 1, 1, tzinfo=UTC), datetime(2024, 2, 29, tzinfo=UTC)),
        ("29/02", datetime(2024, 3, 1, tzinfo=UTC), datetime(2028, 2, 29, tzinfo=UTC)),
        ("29/02", datetime(2025, 4, 1, tzinfo=UTC), datetime(2028, 2, 29, tzinfo=UTC)),
        ("29/02", datetime(2096, 3, 1, tzinfo=UTC), datetime(2104, 2, 29, tzinfo=UTC)),
    ],
)
def test_parse_short_date(date_str, now, expected, time_stub):
    time_stub._value = now
    assert RecordDate.parse(date_str, time_stub) == expected


@pytest.mark.parametrize(
    ("date_str", "expected"),
    [
        ("15/03/2020", datetime(2020, 3, 15, tzinfo=UTC)),
        ("29/02/2024", datetime(2024, 2, 29, tzinfo=UTC)),
    ],
)
def test_parse_full_date(date_str, expected):
    assert RecordDate.parse(date_str) == expected


@pytest.mark.parametrize(
    "date_str",
    [
        "31/04",
        "32/01",
        "00/01",
        "01/13",
        "29/02/2025",
        "31/02/2024",
        "invalid",
        "",
        "15-03",
        "15/03/25",
    ],
)
def test_parse_invalid_date(date_str, time_stub):
    with pytest.raises(ValueError):
        RecordDate.parse(date_str, time_stub)


@pytest.mark.parametrize(
    ("date_str", "expected"),
    [
        ("15/03", True),
        ("29/02", True),
        ("31/04", False),
        ("32/01", False),
        ("invalid", False),
        ("15/03/2025", True),
        ("29/02/2025", False),
    ],
)
def test_matches(date_str, expected, time_stub, monkeypatch):
    monkeypatch.setattr(RecordDate, "time_provider", time_stub)
    assert RecordDate.matches(date_str) is expected
