"""Path conventions and discovery for ES0-file-transfer."""

from __future__ import annotations

import datetime
import os
from pathlib import Path


def get_app_data_root() -> Path:
    """Return %LOCALAPPDATA%\\ES0\\es0-file-transfer\\."""
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        root = Path(local_app_data) / "ES0" / "es0-file-transfer"
    else:
        root = Path.home() / ".es0-file-transfer"
    root.mkdir(parents=True, exist_ok=True)
    return root


def get_default_config_path() -> Path:
    """Return default config.ini path."""
    return get_app_data_root() / "config.ini"


def get_audit_log_path(dt: datetime.datetime | None = None) -> Path:
    """Return audit log path: %LOCALAPPDATA%\\ES0\\es0-file-transfer\\logs\\YYYY-MM.jsonl."""
    now = dt or datetime.datetime.now()
    log_dir = get_app_data_root() / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    return log_dir / f"{now.strftime('%Y-%m')}.jsonl"


def get_harness_skill_dir(harness_name: str) -> Path:
    """Return target skill directory for harness."""
    home = Path.home()
    if harness_name == "antigravity":
        return home / ".gemini" / "config" / "skills" / "es0-file-transfer"
    elif harness_name == "claude":
        return home / ".claude" / "skills" / "es0-file-transfer"
    elif harness_name == "opencode":
        return home / ".config" / "opencode" / "skills" / "es0-file-transfer"
    else:
        raise ValueError(f"Unknown harness: {harness_name}")


def is_same_path(p1: Path, p2: Path) -> bool:
    """Return True if both paths resolve to the same filesystem location."""
    try:
        return os.path.samefile(p1, p2)
    except (FileNotFoundError, ValueError, OSError):
        return p1.resolve() == p2.resolve()
