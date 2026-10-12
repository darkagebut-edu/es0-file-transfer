"""Named mutex for single-instance execution."""

from __future__ import annotations

from typing import Any

import win32api
import win32event
import winerror

from es0_file_transfer.core.errors import Es0Error

MUTEX_NAME = r"Local\ES0_FILE_TRANSFER"


class SingleInstanceLock:
    """Context manager for named mutex single-instance lock."""

    def __init__(self, mutex_name: str = MUTEX_NAME) -> None:
        self.mutex_name = mutex_name
        self.handle: Any = None

    def acquire(self) -> None:
        try:
            self.handle = win32event.CreateMutex(None, True, self.mutex_name)  # type: ignore[arg-type]
            last_err = win32api.GetLastError()
            if last_err == winerror.ERROR_ALREADY_EXISTS:
                if self.handle:
                    win32api.CloseHandle(self.handle)
                    self.handle = None
                raise Es0Error(
                    "E_BUSY",
                    "Another es0-file-transfer process is currently running",
                    hint="Wait for the other process to finish and retry",
                    retryable=True,
                    retry_after_sec=5,
                )
        except Es0Error:
            raise
        except Exception as e:
            raise Es0Error("E_INTERNAL", f"Failed to acquire single instance lock: {e}") from e

    def release(self) -> None:
        if self.handle:
            try:
                win32event.ReleaseMutex(self.handle)
                win32api.CloseHandle(self.handle)
            except Exception:
                pass
            finally:
                self.handle = None

    def __enter__(self) -> SingleInstanceLock:
        self.acquire()
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.release()
