import datetime

import pytest

from es0_file_transfer.core.errors import Es0Error
from es0_file_transfer.core.validate import (
    parse_iso_time,
    sanitize_desc,
    validate_id,
    validate_path,
    validate_regex,
    validate_string,
    validate_time_range,
)


def test_validate_string_clean():
    assert validate_string("normal_string", "test") == "normal_string"


def test_validate_string_control_chars():
    with pytest.raises(Es0Error) as exc_info:
        validate_string("bad\x00char", "test")
    assert exc_info.value.code == "E_INPUT"


def test_validate_string_unmatched_quote():
    with pytest.raises(Es0Error) as exc_info:
        validate_string('bad "quote', "test")
    assert exc_info.value.code == "E_INPUT"


def test_validate_string_whitespace():
    with pytest.raises(Es0Error) as exc_info:
        validate_string("  padded  ", "test")
    assert exc_info.value.code == "E_INPUT"


def test_sanitize_desc():
    assert sanitize_desc("line1\nline2\rline3\t") == "line1 line2 line3"
    assert len(sanitize_desc("a" * 150)) == 100
    assert sanitize_desc(None) == ""


def test_validate_path_wildcard(tmp_path):
    with pytest.raises(Es0Error) as exc_info:
        validate_path(str(tmp_path / "*.txt"))
    assert exc_info.value.code == "E_INPUT"


def test_validate_path_nonexistent():
    with pytest.raises(Es0Error) as exc_info:
        validate_path("non_existent_file_path_12345.xyz", must_exist=True)
    assert exc_info.value.code == "E_INPUT"


def test_validate_regex():
    re_obj = validate_regex(r"^data_\d+\.csv$")
    assert re_obj.search("data_123.CSV") is not None

    with pytest.raises(Es0Error):
        validate_regex("[unclosed")  # Invalid regex


def test_validate_id():
    assert validate_id("a1b2c3d4e5f6") == "a1b2c3d4e5f6"
    with pytest.raises(Es0Error):
        validate_id("invalid-id")


def test_parse_iso_time():
    dt1 = parse_iso_time("2026-10-12")
    assert dt1 == datetime.datetime(2026, 10, 12, 0, 0, 0)

    dt2 = parse_iso_time("2026-10-12", is_until=True)
    assert dt2 == datetime.datetime(2026, 10, 12, 23, 59, 59)

    dt3 = parse_iso_time("2026-10-12T14:30")
    assert dt3 == datetime.datetime(2026, 10, 12, 14, 30, 0)

    # Natural language must be rejected
    with pytest.raises(Es0Error) as exc_info:
        parse_iso_time("어제")
    assert exc_info.value.code == "E_INPUT"


def test_validate_time_range():
    since, until = validate_time_range("2026-10-10", "2026-10-12")
    assert since is not None and until is not None
    assert since < until

    with pytest.raises(Es0Error):
        validate_time_range("2026-10-15", "2026-10-10")


def test_validate_path_empty():
    with pytest.raises(Es0Error) as exc_info:
        validate_path("", field_name="path", must_exist=False)
    assert exc_info.value.code == "E_INPUT"
    assert "must not be empty" in exc_info.value.message
