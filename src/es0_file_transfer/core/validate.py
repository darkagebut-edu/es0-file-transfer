"""Validation utilities for ES0 inputs."""

from __future__ import annotations

import datetime
import re
from pathlib import Path
from typing import Pattern

from es0_file_transfer.core.errors import Es0Error

ID_PATTERN = re.compile(r"^[0-9a-f]{12}$")
CONTROL_CHARS_PATTERN = re.compile(r"[\x00-\x1f\x7f]")
INVALID_QUOTES = [
    ('"', 1),
    ("'", 1),
    ("“", 1),
    ("”", 1),
]


def validate_string(
    val: str,
    field_name: str,
    allow_newlines: bool = False,
    allow_tabs: bool = False,
    strip: bool = False,
) -> str:
    """Validate string input against control characters, U+FFFD, unmatched quotes, leading/trailing whitespace."""
    if not isinstance(val, str):
        raise Es0Error("E_INPUT", f"{field_name} must be a string", hint="Provide a valid string")

    if "\ufffd" in val:
        raise Es0Error(
            "E_INPUT",
            f"{field_name} contains invalid unicode character U+FFFD",
            hint="Ensure input encoding is valid UTF-8",
        )

    if not strip:
        if val != val.strip():
            raise Es0Error(
                "E_INPUT",
                f"{field_name} must not have leading or trailing whitespace",
                hint="Remove leading/trailing spaces",
            )

    # Check unmatched quotes
    for q, _ in [('"', 1), ("'", 1)]:
        if val.count(q) % 2 != 0:
            raise Es0Error(
                "E_INPUT", f"{field_name} has unmatched quote: {q}", hint="Check your quoting"
            )

    # Check control characters
    for ch in val:
        code = ord(ch)
        if code < 0x20 or code == 0x7F:
            if allow_newlines and ch in ("\r", "\n"):
                continue
            if allow_tabs and ch == "\t":
                continue
            raise Es0Error(
                "E_INPUT",
                f"{field_name} contains invalid control character 0x{code:02x}",
                hint="Remove control characters or newlines from input",
            )

    return val


def sanitize_desc(desc: str | None) -> str:
    """Sanitize description: replace newlines with spaces, strip, truncate to 100 chars."""
    if desc is None:
        return ""
    # Check U+FFFD
    if "\ufffd" in desc:
        raise Es0Error("E_INPUT", "description contains invalid unicode character U+FFFD")
    # Replace newlines/tabs with space
    cleaned = re.sub(r"[\r\n\t]+", " ", desc).strip()
    # Check control characters
    for ch in cleaned:
        code = ord(ch)
        if code < 0x20 or code == 0x7F:
            raise Es0Error(
                "E_INPUT", f"description contains invalid control character 0x{code:02x}"
            )
    if len(cleaned) > 100:
        cleaned = cleaned[:100]
    return cleaned


def validate_path(path_str: str, field_name: str = "path", must_exist: bool = True) -> Path:
    """Validate path string: reject wildcards, resolve to absolute Path."""
    validate_string(path_str, field_name)
    if not path_str.strip():
        raise Es0Error(
            "E_INPUT",
            f"{field_name} must not be empty",
            hint="Specify a valid non-empty path",
        )
    if "*" in path_str or "?" in path_str:
        raise Es0Error(
            "E_INPUT",
            f"{field_name} must not contain wildcards (* or ?): {path_str}",
            hint="Specify exact paths without wildcards",
        )

    p = Path(path_str).expanduser().resolve()
    if must_exist and not p.exists():
        raise Es0Error(
            "E_INPUT",
            f"{field_name} does not exist: {p}",
            hint="Verify that the file or directory exists",
        )
    return p


def validate_regex(pattern_str: str, field_name: str = "name_regex") -> Pattern[str]:
    """Validate regex string: <= 256 chars, compiles with re.IGNORECASE."""
    validate_string(pattern_str, field_name)
    if len(pattern_str) > 256:
        raise Es0Error(
            "E_INPUT", f"{field_name} must be 256 characters or fewer", hint="Shorten regex pattern"
        )
    try:
        return re.compile(pattern_str, re.IGNORECASE)
    except re.error as e:
        raise Es0Error(
            "E_INPUT",
            f"{field_name} is an invalid regular expression: {e}",
            hint="Provide a valid python regex",
        ) from e


def validate_id(id_str: str, field_name: str = "id") -> str:
    """Validate 12-hex character ID."""
    validate_string(id_str, field_name)
    if not ID_PATTERN.match(id_str):
        raise Es0Error(
            "E_INPUT",
            f"{field_name} must be 12 lowercase hexadecimal characters: '{id_str}'",
            hint="Expected format: ^[0-9a-f]{12}$",
        )
    return id_str


def parse_iso_time(
    time_str: str, is_until: bool = False, field_name: str = "time"
) -> datetime.datetime:
    """Parse ISO time: YYYY-MM-DD, YYYY-MM-DDTHH:MM, or YYYY-MM-DDTHH:MM:SS."""
    validate_string(time_str, field_name)
    # Check if natural language
    if re.search(r"[\uac00-\ud7a3]", time_str) or any(
        w in time_str.lower() for w in ["yesterday", "today", "ago", "now"]
    ):
        raise Es0Error(
            "E_INPUT",
            f"Natural language time expression is not accepted: '{time_str}'",
            hint="Use ISO 8601 format: YYYY-MM-DD, YYYY-MM-DDTHH:MM, or YYYY-MM-DDTHH:MM:SS",
        )

    # Date only: YYYY-MM-DD
    m_date = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", time_str)
    if m_date:
        y, m, d = int(m_date.group(1)), int(m_date.group(2)), int(m_date.group(3))
        try:
            if is_until:
                return datetime.datetime(y, m, d, 23, 59, 59)
            return datetime.datetime(y, m, d, 0, 0, 0)
        except ValueError as e:
            raise Es0Error(
                "E_INPUT", f"Invalid date: '{time_str}'", hint="Provide a valid date"
            ) from e

    # Datetime: YYYY-MM-DDTHH:MM or YYYY-MM-DDTHH:MM:SS
    m_dt = re.match(r"^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})(?::(\d{2}))?$", time_str)
    if m_dt:
        y, m, d = int(m_dt.group(1)), int(m_dt.group(2)), int(m_dt.group(3))
        hh, mm = int(m_dt.group(4)), int(m_dt.group(5))
        ss = int(m_dt.group(6)) if m_dt.group(6) is not None else (59 if is_until else 0)
        try:
            return datetime.datetime(y, m, d, hh, mm, ss)
        except ValueError as e:
            raise Es0Error(
                "E_INPUT", f"Invalid datetime: '{time_str}'", hint="Provide a valid date and time"
            ) from e

    raise Es0Error(
        "E_INPUT",
        f"Invalid time format: '{time_str}'",
        hint="Use ISO 8601 format: YYYY-MM-DD, YYYY-MM-DDTHH:MM, or YYYY-MM-DDTHH:MM:SS",
    )


def validate_time_range(
    since_str: str | None, until_str: str | None
) -> tuple[datetime.datetime | None, datetime.datetime | None]:
    """Validate since and until time strings, ensuring since <= until."""
    since_dt = parse_iso_time(since_str, is_until=False, field_name="since") if since_str else None
    until_dt = parse_iso_time(until_str, is_until=True, field_name="until") if until_str else None

    if since_dt and until_dt and since_dt > until_dt:
        raise Es0Error(
            "E_INPUT",
            f"since ({since_str}) cannot be later than until ({until_str})",
            hint="Ensure since <= until",
        )
    return since_dt, until_dt
