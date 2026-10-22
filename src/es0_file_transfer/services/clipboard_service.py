"""Clipboard service implementation."""

from __future__ import annotations

import datetime
import hashlib
from pathlib import Path

import win32clipboard
import win32con

from es0_file_transfer.adapters.uia.win32 import set_clipboard_text
from es0_file_transfer.core.errors import Es0Error
from es0_file_transfer.core.models import ClipboardData
from es0_file_transfer.ports.driver import FtcDriver


class ClipboardService:
    def __init__(self, driver: FtcDriver) -> None:
        self.driver = driver

    def execute(
        self,
        text: str | None = None,
        text_file: Path | None = None,
        from_os: bool = False,
        dry_run: bool = False,
    ) -> ClipboardData:
        source_name = "text"
        content = ""

        if text is not None:
            content = text
            source_name = "text"
        elif text_file is not None:
            if not text_file.exists():
                raise Es0Error("E_INPUT", f"Text file does not exist: {text_file}")
            try:
                content = text_file.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                content = text_file.read_text(encoding="cp949")
            source_name = "text-file"
        elif from_os:
            source_name = "from-os"
            try:
                win32clipboard.OpenClipboard()
                try:
                    raw_clip = win32clipboard.GetClipboardData(win32con.CF_UNICODETEXT)
                    content = str(raw_clip) if raw_clip else ""
                finally:
                    win32clipboard.CloseClipboard()  # type: ignore[no-untyped-call]
            except Exception as e:
                raise Es0Error("E_FS", f"Failed to read from OS clipboard: {e}") from e
        else:
            raise Es0Error("E_INPUT", "One of --text, --text-file, or --from-os must be provided")

        length = len(content)
        sha256 = hashlib.sha256(content.encode("utf-8")).hexdigest()
        sent_at = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if dry_run:
            return ClipboardData(
                source=source_name,
                length=length,
                sha256=sha256,
                sent_at=sent_at,
            )

        if text is not None or text_file is not None:
            set_clipboard_text(content)

        self.driver.ensure_session()
        try:
            self.driver.send_clipboard()
        finally:
            if hasattr(self.driver, "cleanup"):
                try:
                    self.driver.cleanup()
                except Exception:
                    pass

        return ClipboardData(
            source=source_name,
            length=length,
            sha256=sha256,
            sent_at=sent_at,
        )
