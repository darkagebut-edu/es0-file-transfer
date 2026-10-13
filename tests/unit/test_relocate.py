import pytest

from es0_file_transfer.infra.relocate import (
    ConflictSkipError,
    relocate_file,
    snapshot_dir,
    wait_new_file,
)


def test_snapshot_and_relocate(tmp_path):
    download_dir = tmp_path / "downloads"
    download_dir.mkdir()
    dest_dir = tmp_path / "dest"

    before = snapshot_dir(download_dir)
    f = download_dir / "sample.txt"
    f.write_text("hello world")

    found = wait_new_file(download_dir, "sample.txt", before, timeout_sec=2)
    assert found == f

    final_path, size, sha256 = relocate_file(found, dest_dir, on_conflict="suffix")
    assert final_path.exists()
    assert size == 11
    assert not f.exists()  # Moved


def test_relocate_conflict_skip(tmp_path):

    dest_dir = tmp_path / "dest"
    dest_dir.mkdir()
    existing = dest_dir / "target.txt"
    existing.write_text("existing content")

    download_dir = tmp_path / "downloads"
    download_dir.mkdir()
    new_download = download_dir / "target.txt"
    new_download.write_text("new content")

    with pytest.raises(ConflictSkipError):
        relocate_file(new_download, dest_dir, on_conflict="skip")

    # Verify temp download was unlinked so Downloads is clean
    assert not new_download.exists()
    # Verify existing file preserved
    assert existing.read_text() == "existing content"


def test_relocate_same_directory(tmp_path):
    download_dir = tmp_path / "downloads"
    download_dir.mkdir()
    f = download_dir / "already_here.txt"
    f.write_text("stay in place", encoding="utf-8")

    # When source_file is already in dest_dir, relocation should be skipped
    final_path, size, sha256 = relocate_file(f, download_dir, on_conflict="suffix")
    assert final_path == f
    assert final_path.exists()
    assert size == len("stay in place".encode("utf-8"))
    assert not (download_dir / "already_here (1).txt").exists()

    # Even with on_conflict='skip', it should not raise ConflictSkipError or unlink
    final_path_skip, size_skip, sha_skip = relocate_file(f, download_dir, on_conflict="skip")
    assert final_path_skip == f
    assert f.exists()
    assert size_skip == size
    assert sha_skip == sha256
