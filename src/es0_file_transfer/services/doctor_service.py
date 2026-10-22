"""Doctor diagnostic service implementation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from es0_file_transfer.adapters.uia.session import find_ftc_processes
from es0_file_transfer.core.errors import Es0Error
from es0_file_transfer.core.models import CheckItem, DoctorData
from es0_file_transfer.infra.config import AppConfig
from es0_file_transfer.infra.paths import get_audit_log_path, get_harness_skill_dir
from es0_file_transfer.ports.driver import FtcDriver


class DoctorService:
    def __init__(self, config: AppConfig, driver: FtcDriver | None = None) -> None:
        self.config = config
        self.driver = driver

    def execute(self, dump_ui_path: Path | None = None) -> DoctorData:
        checks: list[CheckItem] = []

        # 1. config.exists
        cfg_path = (
            Path(self.config.config_source) if self.config.config_source != "defaults" else None
        )
        cfg_exists = cfg_path is not None and cfg_path.exists()
        checks.append(
            CheckItem(
                id="config.exists",
                ok=cfg_exists,
                detail=f"Config source: {self.config.config_source}",
                fix="Run `setup config` to create a valid config.ini" if not cfg_exists else None,
            )
        )

        # 2. config.required_keys & user_pw.set
        has_id = bool(self.config.ftc.user_id)
        has_pw = bool(self.config.ftc.user_pw)
        checks.append(
            CheckItem(
                id="config.required_keys",
                ok=has_id and has_pw,
                detail=f"user_id: {self.config.ftc.user_id or '(missing)'}, user_pw.set: {has_pw}",
                fix="Configure user_id and user_pw in config.ini"
                if not (has_id and has_pw)
                else None,
            )
        )

        # 3. ftc.exe_exists
        exe_exists = self.config.ftc.program_path.exists()
        checks.append(
            CheckItem(
                id="ftc.exe_exists",
                ok=exe_exists,
                detail=f"FTC executable at {self.config.ftc.program_path}",
                fix="Update ftc.program_path in config.ini" if not exe_exists else None,
            )
        )

        # 4. ftc.process
        pids = find_ftc_processes(self.config.ftc.program_path.name)
        checks.append(
            CheckItem(
                id="ftc.process",
                ok=True,
                detail=f"Running FTC process PIDs: {pids}"
                if pids
                else "FTC process not currently running",
            )
        )

        # 5. profile.valid
        valid_profile = self.config.ftc.profile in ("internet", "intranet")
        checks.append(
            CheckItem(
                id="profile.valid",
                ok=valid_profile,
                detail=f"Profile: {self.config.ftc.profile}",
                fix="Set profile = internet or intranet in config.ini"
                if not valid_profile
                else None,
            )
        )

        # 6. paths.log_writable
        log_path = get_audit_log_path()
        log_ok = False
        try:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            with open(log_path, "a", encoding="utf-8") as f:
                f.write("")
            log_ok = True
        except Exception:
            pass

        checks.append(
            CheckItem(
                id="paths.log_writable",
                ok=log_ok,
                detail=f"Audit log path: {log_path}",
                fix="Ensure write permissions on %LOCALAPPDATA%\\ES0\\es0-file-transfer\\logs"
                if not log_ok
                else None,
            )
        )

        # 7. harness checks
        for h_name in ["antigravity", "claude", "opencode"]:
            s_dir = get_harness_skill_dir(h_name)
            s_installed = (s_dir / "SKILL.md").exists()
            checks.append(
                CheckItem(
                    id=f"harness.{h_name}.installed",
                    ok=s_installed,
                    detail=f"Skill directory: {s_dir}",
                    fix=f"Run `setup install --target {h_name}`" if not s_installed else None,
                )
            )

            p_ok = False
            p_detail = ""
            if h_name == "opencode":
                cfg_f = Path.home() / ".config" / "opencode" / "opencode.json"
                if cfg_f.exists():
                    try:
                        c_data = json.loads(cfg_f.read_text(encoding="utf-8"))
                        b_perms = c_data.get("permission", {}).get("bash", {})
                        if any("es0-file-transfer" in k for k in b_perms):
                            p_ok = True
                            p_detail = f"Permissions found in {cfg_f}"
                        else:
                            p_detail = f"es0-file-transfer permission missing in {cfg_f}"
                    except Exception as e:
                        p_detail = f"Error reading {cfg_f}: {e}"
                else:
                    p_detail = f"Config file not found: {cfg_f}"
            elif h_name == "claude":
                cfg_f = Path.home() / ".claude" / "settings.json"
                if cfg_f.exists():
                    try:
                        c_data = json.loads(cfg_f.read_text(encoding="utf-8"))
                        a_perms = c_data.get("permissions", {}).get("allow", [])
                        if any("es0-file-transfer" in str(k) for k in a_perms):
                            p_ok = True
                            p_detail = f"Permissions found in {cfg_f}"
                        else:
                            p_detail = f"es0-file-transfer permission missing in {cfg_f}"
                    except Exception as e:
                        p_detail = f"Error reading {cfg_f}: {e}"
                else:
                    p_detail = f"Config file not found: {cfg_f}"
            elif h_name == "antigravity":
                cfg_f = Path.home() / ".gemini" / "config" / "config.json"
                if not cfg_f.exists():
                    alt_cfg = Path.home() / ".gemini" / "antigravity" / "config.json"
                    if alt_cfg.exists():
                        cfg_f = alt_cfg
                if cfg_f.exists():
                    try:
                        c_data = json.loads(cfg_f.read_text(encoding="utf-8"))
                        a_perms = (
                            c_data.get("userSettings", {})
                            .get("globalPermissionGrants", {})
                            .get("allow", [])
                        )
                        if any("es0-file-transfer" in str(k) for k in a_perms):
                            p_ok = True
                            p_detail = f"Permissions found in {cfg_f}"
                        else:
                            p_detail = f"es0-file-transfer permission missing in {cfg_f}"
                    except Exception as e:
                        p_detail = f"Error reading {cfg_f}: {e}"
                else:
                    p_detail = f"Config file not found: {cfg_f}"

            checks.append(
                CheckItem(
                    id=f"harness.{h_name}.permissions",
                    ok=p_ok,
                    detail=p_detail,
                    fix=f"Run `setup install --target {h_name}`" if not p_ok else None,
                )
            )

        dump_path_str: str | None = None
        if dump_ui_path:
            dump_data: dict[str, Any] = {}
            if self.driver:
                dump_data = self.driver.dump_ui()
            dump_ui_path.write_text(
                json.dumps(dump_data, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            dump_path_str = str(dump_ui_path.resolve())

        # If any essential check failed, raise appropriate error
        failed_checks = [c for c in checks if not c.ok]
        if failed_checks:
            cfg_fails = [c for c in failed_checks if c.id.startswith("config")]
            if cfg_fails:
                raise Es0Error(
                    "E_CONFIG",
                    f"Doctor check failed: {cfg_fails[0].detail}",
                    details={"checks": [c.model_dump() for c in checks]},
                )
            exe_fails = [c for c in failed_checks if c.id == "ftc.exe_exists"]
            if exe_fails:
                raise Es0Error(
                    "E_CONFIG",
                    f"Doctor check failed: {exe_fails[0].detail}",
                    details={"checks": [c.model_dump() for c in checks]},
                )

        return DoctorData(checks=checks, dump_path=dump_path_str)
