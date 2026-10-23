"""File download detection, stabilization, relocation, and hashing."""

from __future__ import annotations

import hashlib
import shutil
import time
from pathlib import Path
from typing import Any, Set

from es0_file_transfer.core.errors import Es0Error
from es0_file_transfer.core.naming import resolve_conflict_path
from es0_file_transfer.infra.paths import is_same_path


def compute_sha256(path: Path) -> str:
    """Compute SHA-256 hex digest of a file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def snapshot_dir(dir_path: Path) -> Set[Path]:
    """Return set of file paths currently in directory."""
    if not dir_path.exists():
        return set()
    return {p for p in dir_path.iterdir() if p.is_file()}


def wait_new_file(
    download_dir: Path,
    expected_name: str,
    before_snapshot: Set[Path],
    timeout_sec: int = 30,
    on_poll: Any | None = None,
) -> Path:
    """
    Poll download_dir for a new file matching expected_name or expected_name with suffix.
    Wait until file size stabilizes.
    """
    start_time = time.time()
    deadline = start_time + timeout_sec
    target_stem = Path(expected_name).stem
    target_ext = Path(expected_name).suffix

    new_file: Path | None = None
    poll_idx = 0

    while time.time() < deadline:
        current_files = snapshot_dir(download_dir)
        diff = current_files - before_snapshot
        for p in diff:
            # Check exact match or (1) suffix
            if p.name == expected_name or (
                p.stem.startswith(target_stem) and p.suffix == target_ext
            ):
                new_file = p
                break
        if not new_file:
            exact = download_dir / expected_name
            try:
                if exact.exists() and exact.stat().st_mtime >= (start_time - 1.0):
                    new_file = exact
            except Exception:
                pass
        if new_file:
            break
        poll_idx += 1
        if on_poll is not None:
            try:
                on_poll(poll_idx, time.time() - start_time)
            except Exception:
                pass
        time.sleep(0.15)

    if not new_file:
        raise Es0Error(
            "E_FS",
            f"Downloaded file '{expected_name}' not found in '{download_dir}' within {timeout_sec}s",
            hint="Check FTC download directory and network status",
        )

    # Wait for file size stabilization
    last_size = -1
    for _ in range(15):
        try:
            cur_size = new_file.stat().st_size
            if cur_size == last_size and cur_size > 0:
                break
            last_size = cur_size
        except OSError:
            pass
        time.sleep(0.1)

    return new_file


class ConflictSkipError(Es0Error):
    """Raised when on_conflict='skip' and destination file already exists."""

    def __init__(self, file_name: str, dest_dir: Path) -> None:
        super().__init__(
            "E_FS",
            f"File '{file_name}' already exists in '{dest_dir}' and conflict policy is skip",
        )


def relocate_file(
    source_file: Path,
    dest_dir: Path,
    on_conflict: str = "suffix",
) -> tuple[Path, int, str]:
    """
    Relocate downloaded file to destination directory.
    Returns (final_path, size, sha256).
    """
    if dest_dir.is_file():
        raise Es0Error(
            "E_FS",
            f"Destination '{dest_dir}' is an existing file, not a directory",
            hint="Ensure destination is a directory",
        )
    dest_dir.mkdir(parents=True, exist_ok=True)
    if is_same_path(source_file.parent, dest_dir):
        size = source_file.stat().st_size
        sha256 = compute_sha256(source_file)
        return source_file, size, sha256

    target_path = resolve_conflict_path(dest_dir, source_file.name, on_conflict)

    if target_path is None:
        # on_conflict == 'skip'
        try:
            source_file.unlink(missing_ok=True)
        except Exception:
            pass
        raise ConflictSkipError(source_file.name, dest_dir)

    try:
        shutil.move(str(source_file), str(target_path))
    except Exception as e:
        raise Es0Error("E_FS", f"Failed to move '{source_file}' to '{target_path}': {e}") from e

    size = target_path.stat().st_size
    sha256 = compute_sha256(target_path)
    return target_path, size, sha256
