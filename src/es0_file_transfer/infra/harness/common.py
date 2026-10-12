"""Harness installation and permission management."""

from __future__ import annotations

import datetime
import json
import shutil
from pathlib import Path

from es0_file_transfer.core.errors import Es0Error
from es0_file_transfer.core.models import InstallTargetResult
from es0_file_transfer.infra.paths import get_harness_skill_dir


def backup_file(file_path: Path) -> Path:
    """Create a backup of a file with timestamp suffix .es0bak-YYYYMMDDHHMMSS."""
    timestamp = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
    backup_path = file_path.with_name(f"{file_path.name}.es0bak-{timestamp}")
    shutil.copy2(str(file_path), str(backup_path))
    return backup_path


def copy_skill_files(target_dir: Path, skill_source_dir: Path | None = None) -> list[str]:
    """Copy SKILL.md and references to target harness skill directory."""
    if skill_source_dir is None:
        # Look in repository skill/ directory
        curr = Path(__file__).resolve().parent
        for _ in range(5):
            candidate = curr / "skill"
            if candidate.exists() and (candidate / "SKILL.md").exists():
                skill_source_dir = candidate
                break
            curr = curr.parent

    copied_files: list[str] = []
    target_dir.mkdir(parents=True, exist_ok=True)

    if skill_source_dir and skill_source_dir.exists():
        for item in skill_source_dir.iterdir():
            dest = target_dir / item.name
            if item.is_file():
                shutil.copy2(str(item), str(dest))
                copied_files.append(item.name)
            elif item.is_dir():
                shutil.copytree(str(item), str(dest), dirs_exist_ok=True)
                copied_files.append(f"{item.name}/")

    return copied_files


def install_antigravity(exe_path: Path, dry_run: bool = False) -> InstallTargetResult:
    """Install skill and register command permission in Antigravity config.json."""
    config_file = Path.home() / ".gemini" / "config" / "config.json"
    skill_dir = get_harness_skill_dir("antigravity")
    exe_str = str(exe_path.resolve())
    grant_entry = {
        "action": "command",
        "target": exe_str,
    }

    copied: list[str] = ["SKILL.md", "references/"]
    permissions_added: list[str] = []
    backup_path_str: str | None = None

    if config_file.exists():
        try:
            with open(config_file, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            raise Es0Error(
                "E_CONFIG",
                f"Failed to parse Antigravity config {config_file}: {e}",
                hint="Manually check JSON syntax in config.json",
            ) from e

        user_settings = data.setdefault("userSettings", {})
        global_grants = user_settings.setdefault("globalPermissionGrants", {})
        allow_list = global_grants.setdefault("allow", [])

        # Check idempotency
        already_has = False
        for entry in allow_list:
            if (
                isinstance(entry, dict)
                and entry.get("action") == "command"
                and entry.get("target") == exe_str
            ):
                already_has = True
                break
            elif isinstance(entry, str) and entry == f"command({exe_str})":
                already_has = True
                break

        if not already_has:
            permissions_added.append(f"command({exe_str})")
            if not dry_run:
                backup = backup_file(config_file)
                backup_path_str = str(backup)
                allow_list.append(grant_entry)
                with open(config_file, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)

    if not dry_run:
        actual_copied = copy_skill_files(skill_dir)
        if actual_copied:
            copied = actual_copied

    return InstallTargetResult(
        name="antigravity",
        skill_dir=str(skill_dir),
        copied=copied,
        permissions_added=permissions_added,
        backup=backup_path_str,
    )


def install_claude(exe_path: Path, dry_run: bool = False) -> InstallTargetResult:
    """Install skill and register permissions in Claude Code settings.json."""
    config_file = Path.home() / ".claude" / "settings.json"
    skill_dir = get_harness_skill_dir("claude")
    exe_str = str(exe_path.resolve())
    perm_entry = f"Bash({exe_str}:*)"

    copied: list[str] = ["SKILL.md", "references/"]
    permissions_added: list[str] = []
    backup_path_str: str | None = None

    if config_file.exists():
        try:
            with open(config_file, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            raise Es0Error(
                "E_CONFIG",
                f"Failed to parse Claude settings {config_file}: {e}",
            ) from e

        perms = data.setdefault("permissions", {})
        allow_list = perms.setdefault("allow", [])

        if perm_entry not in allow_list:
            permissions_added.append(perm_entry)
            if not dry_run:
                backup = backup_file(config_file)
                backup_path_str = str(backup)
                allow_list.append(perm_entry)
                with open(config_file, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)

    if not dry_run:
        actual_copied = copy_skill_files(skill_dir)
        if actual_copied:
            copied = actual_copied

    return InstallTargetResult(
        name="claude",
        skill_dir=str(skill_dir),
        copied=copied,
        permissions_added=permissions_added,
        backup=backup_path_str,
    )


def install_opencode(exe_path: Path, dry_run: bool = False) -> InstallTargetResult:
    """Install skill and register permissions in opencode.json."""
    config_file = Path.home() / ".config" / "opencode" / "opencode.json"
    skill_dir = get_harness_skill_dir("opencode")
    exe_str = str(exe_path.resolve())

    copied: list[str] = ["SKILL.md", "references/"]
    permissions_added: list[str] = []
    backup_path_str: str | None = None

    if config_file.exists():
        try:
            with open(config_file, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            raise Es0Error(
                "E_CONFIG",
                f"Failed to parse opencode config {config_file}: {e}",
            ) from e

        perms = data.setdefault("permission", {})
        bash_perms = perms.setdefault("bash", {})
        key = f"{exe_str} *"
        if key not in bash_perms:
            permissions_added.append(key)
            if not dry_run:
                backup = backup_file(config_file)
                backup_path_str = str(backup)
                bash_perms[key] = "allow"
                with open(config_file, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)

    if not dry_run:
        actual_copied = copy_skill_files(skill_dir)
        if actual_copied:
            copied = actual_copied

    return InstallTargetResult(
        name="opencode",
        skill_dir=str(skill_dir),
        copied=copied,
        permissions_added=permissions_added,
        backup=backup_path_str,
    )
