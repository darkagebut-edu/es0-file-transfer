"""Fake FTC driver for contract and unit testing."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from es0_file_transfer.ports.driver import (
    Attachment,
    FtcSettings,
    InboxPost,
    SentPost,
    SessionInfo,
)


class FakeFtcDriver:
    """In-memory driver for contract tests."""

    def __init__(
        self,
        session_info: SessionInfo | None = None,
        inbox_posts: list[InboxPost] | None = None,
        sent_posts: list[SentPost] | None = None,
        settings: FtcSettings | None = None,
        errors: dict[str, Exception] | None = None,
    ) -> None:
        self._session_info = session_info or SessionInfo(
            is_logged_in=True, window_mode="minimized", main_hwnd=12345, user_id="test_user"
        )
        self._inbox_posts = inbox_posts or []
        self._sent_posts = sent_posts or []
        self._settings = settings or FtcSettings(
            download_dir=Path(r"C:\Downloads"), session_timeout_min=999
        )
        self._errors = errors or {}
        self.calls: list[tuple[str, Any]] = []

    def ensure_session(self) -> SessionInfo:
        self.calls.append(("ensure_session", None))
        if "ensure_session" in self._errors:
            raise self._errors["ensure_session"]
        return self._session_info

    def send_to_me(self, files: list[Path], title: str, desc: str) -> None:
        self.calls.append(("send_to_me", (files, title, desc)))
        if "send_to_me" in self._errors:
            raise self._errors["send_to_me"]

    def send_clipboard(self) -> None:
        self.calls.append(("send_clipboard", None))
        if "send_clipboard" in self._errors:
            raise self._errors["send_clipboard"]

    def list_inbox(self, limit: int = 20, filter_rule: Any | None = None) -> list[InboxPost]:
        self.calls.append(("list_inbox", limit))
        if "list_inbox" in self._errors:
            raise self._errors["list_inbox"]
        return self._inbox_posts[:limit]

    def download(self, post: InboxPost, attachment: Attachment) -> None:
        self.calls.append(("download", (post, attachment)))
        if "download" in self._errors:
            raise self._errors["download"]
        # Increment download count
        attachment.download_count += 1

    def list_sent(self, limit: int = 20) -> list[SentPost]:
        self.calls.append(("list_sent", limit))
        if "list_sent" in self._errors:
            raise self._errors["list_sent"]
        return self._sent_posts[:limit]

    def get_download_dir(self) -> Path:
        self.calls.append(("get_download_dir", None))
        if "get_download_dir" in self._errors:
            raise self._errors["get_download_dir"]
        return self._settings.download_dir

    def get_settings(self) -> FtcSettings:
        self.calls.append(("get_settings", None))
        if "get_settings" in self._errors:
            raise self._errors["get_settings"]
        return self._settings

    def set_settings(self, download_dir: Path | None, session_timeout: int | None) -> FtcSettings:
        self.calls.append(("set_settings", (download_dir, session_timeout)))
        if "set_settings" in self._errors:
            raise self._errors["set_settings"]
        new_dir = download_dir if download_dir is not None else self._settings.download_dir
        new_timeout = (
            session_timeout if session_timeout is not None else self._settings.session_timeout_min
        )
        self._settings = FtcSettings(download_dir=new_dir, session_timeout_min=new_timeout)
        return self._settings

    def dismiss_popups(self, duration_sec: float = 0.6) -> list[str]:
        self.calls.append(("dismiss_popups", duration_sec))
        return []

    def cleanup(self) -> None:
        self.calls.append(("cleanup", None))

    def dump_ui(self) -> dict[str, Any]:
        self.calls.append(("dump_ui", None))
        if "dump_ui" in self._errors:
            raise self._errors["dump_ui"]
        return {
            "root": "FrmFtcClientMain",
            "children": [{"name": "ribbonControl"}, {"name": "packListGridControl"}],
        }
