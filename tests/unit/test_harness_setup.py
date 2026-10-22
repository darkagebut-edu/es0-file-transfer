from __future__ import annotations

import json
from pathlib import Path

from es0_file_transfer.infra.config import AppConfig
from es0_file_transfer.infra.harness.common import (
    copy_skill_files,
    install_antigravity,
    install_claude,
    install_opencode,
)
from es0_file_transfer.services.doctor_service import DoctorService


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


def test_install_antigravity_matches_doctor_check(tmp_path: Path, monkeypatch):
    fake_home = tmp_path / "home"
    monkeypatch.setattr(Path, "home", lambda: fake_home)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "localappdata"))

    exe = tmp_path / "bin" / "es0-file-transfer.exe"
    exe.parent.mkdir(parents=True, exist_ok=True)
    exe.write_text("binary", encoding="utf-8")

    cfg_ini = tmp_path / "config.ini"
    cfg_ini.write_text("[ftc]\nuser_id=test\nuser_pw=secret\n", encoding="utf-8")

    res = install_antigravity(exe, dry_run=False)
    install_claude(exe, dry_run=False)
    install_opencode(exe, dry_run=False)
    assert res.name == "antigravity"
    assert "SKILL.md" in res.copied

    app_cfg = AppConfig(config_source=str(cfg_ini))
    app_cfg.ftc.user_id = "test"
    app_cfg.ftc.user_pw = "secret"
    app_cfg.ftc.program_path = exe

    doc_res = DoctorService(app_cfg).execute()
    ag_inst = next(c for c in doc_res.checks if c.id == "harness.antigravity.installed")
    ag_perm = next(c for c in doc_res.checks if c.id == "harness.antigravity.permissions")
    assert ag_inst.ok is True
    assert ag_perm.ok is True
