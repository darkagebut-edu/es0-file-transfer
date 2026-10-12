import datetime

from es0_file_transfer.core.naming import (
    generate_description,
    generate_tx_id,
    resolve_conflict_path,
)


def test_generate_tx_id():
    dt = datetime.datetime(2026, 10, 12, 14, 30, 45)
    tx = generate_tx_id("CustomPrefix", dt=dt)
    assert tx == "CustomPrefix - 2026-10-12 14:30:45"


def test_generate_description():
    desc = generate_description(["file1.txt", "file2.csv"])
    assert desc == "첨부파일(2개): file1.txt, file2.csv"

    custom_desc = generate_description(["file1.txt"], user_desc="My custom description")
    assert custom_desc == "My custom description"


def test_resolve_conflict_path(tmp_path):
    target = tmp_path / "test.txt"
    target.write_text("orig")

    p_suffix = resolve_conflict_path(tmp_path, "test.txt", on_conflict="suffix")
    assert p_suffix == tmp_path / "test (1).txt"

    p_overwrite = resolve_conflict_path(tmp_path, "test.txt", on_conflict="overwrite")
    assert p_overwrite == target

    p_skip = resolve_conflict_path(tmp_path, "test.txt", on_conflict="skip")
    assert p_skip is None
