"""JSON output envelope and formatting for CLI."""

from __future__ import annotations

import json
import sys
from typing import Any

from es0_file_transfer.core.models import (
    EnvelopeMeta,
    ErrorDetails,
    ErrorEnvelope,
    SuccessEnvelope,
)


def _ensure_utf8_streams() -> None:
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
        if hasattr(sys.stderr, "reconfigure"):
            sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass


def filter_fields(data: Any, fields: list[str]) -> Any:
    """Filter fields in dictionary or list of dictionaries."""
    if not fields:
        return data

    if isinstance(data, dict):
        if "items" in data and isinstance(data["items"], list):
            new_items = []
            for item in data["items"]:
                if isinstance(item, dict):
                    new_items.append({k: v for k, v in item.items() if k in fields})
                else:
                    new_items.append(item)
            res = dict(data)
            res["items"] = new_items
            return res
        else:
            return {k: v for k, v in data.items() if k in fields}

    return data


def print_success(
    command: str,
    data: Any,
    meta: EnvelopeMeta,
    warnings: list[str] | None = None,
    fields: list[str] | None = None,
) -> None:
    """Print success envelope JSON to stdout."""
    _ensure_utf8_streams()
    raw_data = data.model_dump() if hasattr(data, "model_dump") else data
    if fields:
        raw_data = filter_fields(raw_data, fields)

    envelope = SuccessEnvelope(
        ok=True,
        command=command,
        data=raw_data,
        warnings=warnings or [],
        meta=meta,
    )
    sys.stdout.write(json.dumps(envelope.model_dump(), ensure_ascii=False, indent=2) + "\n")
    sys.stdout.flush()


def print_error(
    command: str,
    code: str,
    message: str,
    meta: EnvelopeMeta,
    hint: str = "",
    retryable: bool = False,
    retry_after_sec: int | None = None,
    details: dict[str, Any] | None = None,
) -> None:
    """Print error envelope JSON to stderr."""
    _ensure_utf8_streams()
    err_details = ErrorDetails(
        code=code,
        message=message,
        hint=hint,
        retryable=retryable,
        retry_after_sec=retry_after_sec,
        details=details or {},
    )
    envelope = ErrorEnvelope(
        ok=False,
        command=command,
        error=err_details,
        meta=meta,
    )
    sys.stderr.write(json.dumps(envelope.model_dump(), ensure_ascii=False, indent=2) + "\n")
    sys.stderr.flush()


def print_partial(
    command: str,
    data: Any,
    error_details: dict[str, Any],
    meta: EnvelopeMeta,
    fields: list[str] | None = None,
) -> None:
    """Print partial success to stdout and summary error to stderr."""
    raw_data = data.model_dump() if hasattr(data, "model_dump") else data
    if fields:
        raw_data = filter_fields(raw_data, fields)

    # stdout gets envelope with ok: false
    partial_envelope = {
        "ok": False,
        "command": command,
        "data": raw_data,
        "warnings": [],
        "meta": meta.model_dump(),
    }
    sys.stdout.write(json.dumps(partial_envelope, ensure_ascii=False, indent=2) + "\n")
    sys.stdout.flush()

    # stderr gets error envelope
    print_error(
        command=command,
        code="E_PARTIAL",
        message=error_details.get("message", "Partial operation failure"),
        meta=meta,
        hint="Retry only the failed items",
        retryable=True,
        details=error_details,
    )
