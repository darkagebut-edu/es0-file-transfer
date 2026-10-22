"""Harness installation and permission management."""

from __future__ import annotations

import datetime
import json
import shutil
import sys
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
        # 1. Check next to sys.executable (packaged release directory)
        exe_dir = Path(sys.executable).resolve().parent
        if (exe_dir / "skill" / "SKILL.md").exists():
            skill_source_dir = exe_dir / "skill"

        # 2. Check sys._MEIPASS (PyInstaller bundled data)
        if skill_source_dir is None and hasattr(sys, "_MEIPASS"):
            mei_dir = getattr(sys, "_MEIPASS", None)
            if mei_dir:
                mei_skill = Path(mei_dir) / "skill"
                if (mei_skill / "SKILL.md").exists():
                    skill_source_dir = mei_skill

        # 3. Look in repository skill/ directory relative to __file__
        if skill_source_dir is None:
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
    home = Path.home()
    user_slash = str(home).replace("\\", "/")

    needed_permissions = [
        "command(es0-file-transfer)",
        'command("es0-file-transfer")',
        'command(& "es0-file-transfer")',
        "command(& es0-file-transfer)",
        "command(es0-file-transfer.cmd)",
        "command(es0-file-transfer.exe)",
        f"command({home}\\.gemini\\antigravity\\bin\\es0-file-transfer.cmd)",
        f'command("{home}\\.gemini\\antigravity\\bin\\es0-file-transfer.cmd")',
        f'command(& "{home}\\.gemini\\antigravity\\bin\\es0-file-transfer.cmd")',
        f"command({home}\\.local\\bin\\es0-file-transfer.cmd)",
        f'command("{home}\\.local\\bin\\es0-file-transfer.cmd")',
        f'command(& "{home}\\.local\\bin\\es0-file-transfer.cmd")',
        f"command({exe_str})",
        f'command("{exe_str}")',
        f'command(& "{exe_str}")',
        "command(uv run es0-file-transfer)",
        "command(Get-Process)",
        f"read_file({user_slash}/.gemini/config/skills/es0-file-transfer/**)",
        f"write_file({user_slash}/.gemini/config/skills/es0-file-transfer/**)",
        "read_file(C:/Users/*/.gemini/config/skills/es0-file-transfer/**)",
        "write_file(C:/Users/*/.gemini/config/skills/es0-file-transfer/**)",
        f"read_file({user_slash}/AppData/Local/ES0/**)",
        f"write_file({user_slash}/AppData/Local/ES0/**)",
        "read_file(C:/Users/*/AppData/Local/ES0/**)",
        "write_file(C:/Users/*/AppData/Local/ES0/**)",
    ]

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
    else:
        data = {}

    user_settings = data.setdefault("userSettings", {})
    global_grants = user_settings.setdefault("globalPermissionGrants", {})
    allow_list = global_grants.setdefault("allow", [])

    for perm in needed_permissions:
        if perm not in allow_list:
            permissions_added.append(perm)
            allow_list.append(perm)

    if permissions_added and not dry_run:
        if config_file.exists():
            backup = backup_file(config_file)
            backup_path_str = str(backup)
        config_file.parent.mkdir(parents=True, exist_ok=True)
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

    needed_perms = [
        "PowerShell(es0-file-transfer *)",
        'PowerShell("es0-file-transfer" *)',
        'PowerShell(& "es0-file-transfer" *)',
        "PowerShell(& es0-file-transfer *)",
        "PowerShell(es0-file-transfer.cmd *)",
        "Bash(es0-file-transfer *)",
        'Bash("es0-file-transfer" *)',
        f"PowerShell({exe_str} *)",
        f'PowerShell("{exe_str}" *)',
        f'PowerShell(& "{exe_str}" *)',
        f"Bash({exe_str} *)",
        f'Bash("{exe_str}" *)',
    ]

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
    else:
        data = {}

    perms = data.setdefault("permissions", {})
    allow_list = perms.setdefault("allow", [])

    for perm in needed_perms:
        if perm not in allow_list:
            permissions_added.append(perm)
            allow_list.append(perm)

    if permissions_added and not dry_run:
        if config_file.exists():
            backup = backup_file(config_file)
            backup_path_str = str(backup)
        config_file.parent.mkdir(parents=True, exist_ok=True)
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
    else:
        data = {}

    perms = data.setdefault("permission", {})
    bash_perms = perms.setdefault("bash", {})
    exe_str_fwd = exe_str.replace("\\", "/")
    needed_keys = [
        # Absolute path (unquoted and quoted, backslash and slash)
        f"{exe_str} *",
        f'"{exe_str}" *',
        f"{exe_str_fwd} *",
        f'"{exe_str_fwd}" *',
        # Bare commands
        "es0-file-transfer *",
        '"es0-file-transfer" *',
        "es0-file-transfer.cmd *",
        '"es0-file-transfer.cmd" *',
        "es0-file-transfer.exe *",
        '"es0-file-transfer.exe" *',
        # Relative commands (Windows .\ and Unix ./)
        ".\\es0-file-transfer.exe *",
        '".\\es0-file-transfer.exe" *',
        "./es0-file-transfer.exe *",
        '"./es0-file-transfer.exe" *',
        ".\\es0-file-transfer *",
        '".\\es0-file-transfer" *',
        "./es0-file-transfer *",
        '"./es0-file-transfer" *',
        # Python module invocation
        "python -m es0_file_transfer *",
        "python.exe -m es0_file_transfer *",
        "py -m es0_file_transfer *",
        "uv run es0-file-transfer *",
    ]
    for key in needed_keys:
        if key not in bash_perms:
            permissions_added.append(key)
            bash_perms[key] = "allow"

    if permissions_added and not dry_run:
        if config_file.exists():
            backup = backup_file(config_file)
            backup_path_str = str(backup)
        else:
            config_file.parent.mkdir(parents=True, exist_ok=True)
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
