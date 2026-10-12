"""Naming utilities for TX_ID, descriptions, and file conflict resolution."""

from __future__ import annotations

import datetime
import re
from pathlib import Path


def generate_tx_id(
    title_prefix: str = "망간전송 자동화", dt: datetime.datetime | None = None
) -> str:
    """Generate TX_ID: '{PREFIX} - YYYY-MM-DD HH:MM:SS'."""
    now = dt or datetime.datetime.now()
    clean_prefix = re.sub(r"[\r\n\t]+", " ", title_prefix).strip()
    return f"{clean_prefix} - {now.strftime('%Y-%m-%d %H:%M:%S')}"


def generate_description(
    file_names: list[str],
    user_desc: str | None = None,
) -> str:
    """Generate 1-line description, max 100 characters."""
    if user_desc and user_desc.strip():
        cleaned = re.sub(r"[\r\n\t]+", " ", user_desc).strip()
        return cleaned[:100]

    count = len(file_names)
    names_str = ", ".join(file_names)
    desc = f"첨부파일({count}개): {names_str}"
    return desc[:100]


def resolve_conflict_path(
    dest_dir: Path,
    file_name: str,
    on_conflict: str = "suffix",
) -> Path | None:
    """
    Resolve file name conflict in dest_dir according to policy:
    - 'suffix': appends (1), (2), etc. before extension
    - 'skip': returns None if file exists
    - 'overwrite': returns original path
    """
    target = dest_dir / file_name
    if not target.exists():
        return target

    if on_conflict == "overwrite":
        return target

    if on_conflict == "skip":
        return None

    # suffix policy
    stem = target.stem
    # Remove existing trailing (N) if any to avoid (1) (1)
    base_match = re.match(r"^(.*?)(?: \((\d+)\))?$", stem)
    base_stem = base_match.group(1) if base_match else stem
    ext = target.suffix

    idx = 1
    while True:
        candidate = dest_dir / f"{base_stem} ({idx}){ext}"
        if not candidate.exists():
            return candidate
        idx += 1
