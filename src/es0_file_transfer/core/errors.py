"""ES0 errors and exit code mappings."""

from __future__ import annotations

from typing import Any


class Es0Error(Exception):
    """Base exception for all ES0 errors."""

    def __init__(
        self,
        code: str,
        message: str,
        hint: str | None = None,
        retryable: bool = False,
        retry_after_sec: int | None = None,
        details: dict[str, Any] | None = None,
        exit_code: int | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.hint = hint or ""
        self.retryable = retryable
        self.retry_after_sec = retry_after_sec
        self.details = details or {}
        self.exit_code = exit_code if exit_code is not None else get_exit_code(code)

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "code": self.code,
            "message": self.message,
            "hint": self.hint,
            "retryable": self.retryable,
        }
        if self.retry_after_sec is not None:
            data["retry_after_sec"] = self.retry_after_sec
        if self.details:
            data["details"] = self.details
        return data


ERROR_EXIT_CODES: dict[str, int] = {
    "E_INTERNAL": 1,
    "E_INPUT": 2,
    "E_CONFIG": 3,
    "E_LEGACY_LAUNCH": 4,
    "E_LEGACY_HUNG": 4,
    "E_AUTH": 5,
    "E_UI_TIMEOUT": 6,
    "E_UI_NOT_FOUND": 6,
    "E_UI_UNEXPECTED_POPUP": 6,
    "E_VERIFY_REJECTED": 7,
    "E_LEGACY_REJECTED": 7,
    "E_ATTACH_MISMATCH": 7,
    "E_PARTIAL": 8,
    "E_BUSY": 9,
    "E_FS": 10,
}


def get_exit_code(code: str) -> int:
    return ERROR_EXIT_CODES.get(code, 1)
