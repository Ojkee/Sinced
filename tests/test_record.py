import pytest

from sinced.record import RecordStatusField, make_delta


def test_record_status_invalid_message() -> None:
    with pytest.raises(ValueError, match="'UNKNOWN' is not a valid RecordStatus"):
        RecordStatusField.parse("unknown")


def test_make_delta_invalid_flag_raises() -> None:
    with pytest.raises(ValueError, match="Invalid flag: x, pick from y/m/w/d"):
        make_delta("x")
