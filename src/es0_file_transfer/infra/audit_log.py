"""Audit logging to monthly JSONL files."""

from __future__ import annotations

import json
from typing import Any

from es0_file_transfer.infra.paths import get_audit_log_path


def append_audit_log(entry: dict[str, Any]) -> None:
    """Append sanitized entry to the monthly JSONL audit log."""
    try:
        log_file = get_audit_log_path()
        # Sanitize sensitive fields
        sanitized = dict(entry)
        if "user_pw" in sanitized:
            sanitized["user_pw"] = "***"
        if "data" in sanitized and isinstance(sanitized["data"], dict):
            data_copy = dict(sanitized["data"])
            if "user_pw" in data_copy:
                data_copy["user_pw"] = "***"
            sanitized["data"] = data_copy

        line = json.dumps(sanitized, ensure_ascii=False)
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        # Audit logging failure must never crash the main operation
        pass
