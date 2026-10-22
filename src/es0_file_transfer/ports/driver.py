"""FtcDriver protocol and port data structures."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Protocol

from pydantic import BaseModel, ConfigDict, Field


class SessionInfo(BaseModel):
    model_config = ConfigDict(extra="ignore")

    is_logged_in: bool
    window_mode: str
    main_hwnd: int = 0
    user_id: str = ""


class Attachment(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: str
    size_text: str = ""
    download_count: int = 0
    download_limit: int = 3


class InboxPost(BaseModel):
    model_config = ConfigDict(extra="ignore")

    post_id: str
    title: str
    sender: str = "(untrusted)"
    sent_at: str
    attachments: list[Attachment] = Field(default_factory=list)


class SentPost(BaseModel):
    model_config = ConfigDict(extra="ignore")

    post_id: str
    title: str
    sent_at: str
    approval_state: str
    status: str  # approved | pending | rejected | unknown
    file_count: int = 1


class FtcSettings(BaseModel):
    model_config = ConfigDict(extra="ignore")

    download_dir: Path
    session_timeout_min: int


class FtcDriver(Protocol):
    def ensure_session(self) -> SessionInfo:
        """Ensure FTC is running, logged in, and ready."""
        ...

    def send_to_me(self, files: list[Path], title: str, desc: str) -> None:
        """Send files to self."""
        ...

    def send_clipboard(self) -> None:
        """Trigger FTC send clipboard to destination network."""
        ...

    def list_inbox(self, limit: int = 20, filter_rule: Any | None = None) -> list[InboxPost]:
        """List inbox posts with attachments and download counts."""
        ...

    def download(self, post: InboxPost, attachment: Attachment) -> None:
        """Trigger download of an attachment in an inbox post."""
        ...

    def list_sent(self, limit: int = 20) -> list[SentPost]:
        """List sent posts from sent mailbox."""
        ...

    def get_download_dir(self) -> Path:
        """Return FTC download directory without opening UI settings popup."""
        ...

    def get_settings(self) -> FtcSettings:
        """Get FTC settings (download dir, session timeout)."""
        ...

    def set_settings(self, download_dir: Path | None, session_timeout: int | None) -> FtcSettings:
        """Set FTC settings and return updated settings."""
        ...

    def dismiss_popups(self, duration_sec: float = 0.6) -> list[str]:
        """Dismiss any modal or completion popups."""
        ...

    def cleanup(self) -> None:
        """Clean up FTC popups and minimize main window after operation."""
        ...

    def dump_ui(self) -> dict[str, Any]:
        """Dump UI control tree for diagnostics."""
        ...
