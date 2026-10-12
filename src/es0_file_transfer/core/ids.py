"""Hash-based unique ID generation for posts and files."""

from __future__ import annotations

import hashlib


def compute_post_id(title: str, sent_at: str, sender: str = "") -> str:
    """Compute 12-char hex post_id deterministically."""
    raw = f"{title.strip()}|{sent_at.strip()}|{sender.strip()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]


def compute_file_id(post_id: str, file_name: str, size_val: int | str = 0) -> str:
    """Compute 12-char hex file_id deterministically."""
    raw = f"{post_id.strip()}|{file_name.strip()}|{str(size_val).strip()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]
