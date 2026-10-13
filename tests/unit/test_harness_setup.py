from __future__ import annotations

import json
from pathlib import Path

from es0_file_transfer.infra.harness.common import copy_skill_files, install_opencode


def test_copy_skill_files(tmp_path: Path):
    dest = tmp_path / "skill_dest"
    copied = copy_skill_files(dest)
    assert len(copied) >= 2
    assert "SKILL.md" in copied
    assert (dest / "SKILL.md").exists()
    assert (dest / "references" / "cli.md").exists()


def test_install_opencode(tmp_path: Path, monkeypatch):
    fake_home = tmp_path / "home"
    monkeypatch.setattr(Path, "home", lambda: fake_home)

    exe = tmp_path / "bin" / "es0-file-transfer.exe"
    exe.parent.mkdir(parents=True, exist_ok=True)
    exe.write_text("binary", encoding="utf-8")

    res = install_opencode(exe, dry_run=False)
    assert res.name == "opencode"
    assert "SKILL.md" in res.copied
    assert any("es0-file-transfer.exe *" in p for p in res.permissions_added)

    cfg_file = fake_home / ".config" / "opencode" / "opencode.json"
    assert cfg_file.exists()
    data = json.loads(cfg_file.read_text(encoding="utf-8"))
    assert data["permission"]["bash"][f"{exe.resolve()} *"] == "allow"
    assert data["permission"]["bash"][f'"{exe.resolve()}" *'] == "allow"
    assert data["permission"]["bash"]["es0-file-transfer.exe *"] == "allow"
    assert data["permission"]["bash"][".\\es0-file-transfer.exe *"] == "allow"
    assert data["permission"]["bash"]["./es0-file-transfer.exe *"] == "allow"
    assert data["permission"]["bash"]["python -m es0_file_transfer *"] == "allow"
