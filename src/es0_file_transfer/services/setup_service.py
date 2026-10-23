"""Setup service implementation for config generation and harness installation."""

from __future__ import annotations

import configparser
import sys
import winreg
from pathlib import Path

from es0_file_transfer.core.errors import Es0Error
from es0_file_transfer.core.models import (
    InstallTargetResult,
    SetupConfigData,
    SetupInstallData,
)
from es0_file_transfer.infra.harness.common import (
    install_antigravity,
    install_claude,
    install_opencode,
)
from es0_file_transfer.infra.paths import get_default_config_path

COMMON_FTC_PATHS = [
    Path(r"C:\자료교환클라이언트\FTC_Client_Main.exe"),
    Path(r"C:\Program Files\자료교환클라이언트\FTC_Client_Main.exe"),
    Path(r"C:\Program Files (x86)\자료교환클라이언트\FTC_Client_Main.exe"),
    Path(r"D:\자료교환클라이언트\FTC_Client_Main.exe"),
]


def auto_detect_ftc_path() -> Path | None:
    """Auto-detect FTC_Client_Main.exe from registry and standard paths."""
    # 1. Registry HKLM\Software\자료교환클라이언트
    for root_key in [winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER]:
        for subkey in [r"Software\자료교환클라이언트", r"SOFTWARE\WOW6432Node\자료교환클라이언트"]:
            try:
                with winreg.OpenKey(root_key, subkey) as key:
                    val, _ = winreg.QueryValueEx(key, "Install_Dir")
                    candidate = Path(val) / "FTC_Client_Main.exe"
                    if candidate.exists():
                        return candidate
            except OSError:
                pass

    # 2. Known standard paths
    for p in COMMON_FTC_PATHS:
        if p.exists():
            return p

    return None


class SetupService:
    def setup_config(
        self,
        auto_detect: bool = True,
        program_path: Path | None = None,
        profile: str = "internet",
        dry_run: bool = False,
    ) -> SetupConfigData:
        target_path = get_default_config_path()
        created = not target_path.exists()

        ftc_exe = program_path
        if not ftc_exe and auto_detect:
            ftc_exe = auto_detect_ftc_path()
        if not ftc_exe:
            ftc_exe = COMMON_FTC_PATHS[0]

        parser = configparser.ConfigParser()
        preserved_keys: list[str] = []

        if target_path.exists():
            try:
                parser.read(target_path, encoding="utf-8")
            except Exception:
                parser.read(target_path, encoding="cp949")

            if parser.has_section("ftc"):
                if parser.has_option("ftc", "user_id"):
                    preserved_keys.append("user_id")
                if parser.has_option("ftc", "user_pw"):
                    preserved_keys.append("user_pw")

        # Set values
        if not parser.has_section("ftc"):
            parser.add_section("ftc")
        parser.set("ftc", "program_path", str(ftc_exe))
        parser.set("ftc", "profile", profile)
        if "user_id" not in preserved_keys:
            parser.set("ftc", "user_id", "")
        if "user_pw" not in preserved_keys:
            parser.set("ftc", "user_pw", "")

        if not parser.has_section("behavior"):
            parser.add_section("behavior")
            parser.set("behavior", "window_mode", "minimized")
            parser.set("behavior", "keep_running", "true")
            parser.set("behavior", "kill_hung_instance", "true")
            parser.set("behavior", "login_timeout_sec", "30")
            parser.set("behavior", "ui_timeout_sec", "15")
            parser.set("behavior", "download_wait_sec", "60")

        if not parser.has_section("send"):
            parser.add_section("send")
            parser.set("send", "title_prefix", "망간전송 자동화")
            parser.set("send", "verify", "true")

        if not parser.has_section("receive"):
            parser.add_section("receive")
            parser.set("receive", "max_items", "20")
            parser.set("receive", "on_conflict", "suffix")

        if not parser.has_section("clipboard"):
            parser.add_section("clipboard")
            parser.set("clipboard", "max_chars", "100000")

        added_keys = ["program_path", "profile", "window_mode", "on_conflict"]

        if not dry_run:
            target_path.parent.mkdir(parents=True, exist_ok=True)
            with open(target_path, "w", encoding="utf-8") as f:
                parser.write(f)

        return SetupConfigData(
            config_path=str(target_path.resolve()),
            created=created,
            added_keys=added_keys,
            preserved_keys=preserved_keys,
        )

    def setup_install(
        self,
        target: str = "antigravity",
        dry_run: bool = False,
    ) -> SetupInstallData:
        exe_path = Path(sys.executable).resolve()
        if exe_path.name.lower().startswith("python"):
            candidate_cli = exe_path.parent / "es0-file-transfer.exe"
            if candidate_cli.exists():
                exe_path = candidate_cli
        targets_to_run = ["antigravity", "claude", "opencode"] if target == "all" else [target]

        results: list[InstallTargetResult] = []
        for t in targets_to_run:
            if t == "antigravity":
                results.append(install_antigravity(exe_path, dry_run=dry_run))
            elif t == "claude":
                results.append(install_claude(exe_path, dry_run=dry_run))
            elif t == "opencode":
                results.append(install_opencode(exe_path, dry_run=dry_run))
            else:
                raise Es0Error(
                    "E_INPUT",
                    f"Unknown install target: '{t}'",
                    hint="Choose antigravity, claude, opencode, or all",
                )

        return SetupInstallData(targets=results)
