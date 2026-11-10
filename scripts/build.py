"""Build script for ES0-file-transfer standalone binary."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DIST_DIR = ROOT_DIR / "dist"
BUILD_DIR = ROOT_DIR / "build"
SRC_DIR = ROOT_DIR / "src"
ENTRY_POINT = SRC_DIR / "es0_file_transfer" / "cli" / "main.py"


def main() -> int:
    print(f"Building es0-file-transfer binary from {ENTRY_POINT}...")
    DIST_DIR.mkdir(parents=True, exist_ok=True)

    import shutil

    if shutil.which("pyinstaller"):
        base_cmd = ["pyinstaller"]
    elif shutil.which("uv"):
        base_cmd = ["uv", "run", "--with", "pyinstaller", "pyinstaller"]
    else:
        base_cmd = [sys.executable, "-m", "PyInstaller"]

    cmd = [
        *base_cmd,
        "--noconfirm",
        "--onedir",
        "--contents-directory",
        "_internal",
        "--console",
        "--clean",
        "--name",
        "es0-file-transfer",
        "--distpath",
        str(DIST_DIR),
        "--workpath",
        str(BUILD_DIR),
        "--specpath",
        str(BUILD_DIR),
        "--paths",
        str(SRC_DIR),
        "--copy-metadata",
        "es0-file-transfer",
        "--copy-metadata",
        "pydantic",
        "--add-data",
        f"{ROOT_DIR / 'skill'};skill",
        "--hidden-import",
        "pywinauto",
        "--hidden-import",
        "comtypes",
        "--hidden-import",
        "comtypes.stream",
        "--hidden-import",
        "win32gui",
        "--hidden-import",
        "win32con",
        "--hidden-import",
        "win32process",
        "--hidden-import",
        "win32api",
        "--hidden-import",
        "win32clipboard",
        "--hidden-import",
        "pydantic",
        "--exclude-module",
        "mypy",
        "--exclude-module",
        "pytest",
        "--exclude-module",
        "_pytest",
        "--exclude-module",
        "ruff",
        "--exclude-module",
        "pip",
        "--exclude-module",
        "setuptools",
        str(ENTRY_POINT),
    ]

    print("Executing:", " ".join(cmd))
    res = subprocess.run(cmd, cwd=str(ROOT_DIR))
    if res.returncode != 0:
        print(f"Build failed with exit code {res.returncode}")
        return res.returncode

    onedir_root = DIST_DIR / "es0-file-transfer"
    onedir_exe = onedir_root / "es0-file-transfer.exe"
    onedir_internal = onedir_root / "_internal"

    exe_file = DIST_DIR / "es0-file-transfer.exe"
    dist_internal = DIST_DIR / "_internal"

    if onedir_exe.exists():
        shutil.copy2(str(onedir_exe), str(exe_file))
        if onedir_internal.exists():
            if dist_internal.exists():
                shutil.rmtree(str(dist_internal), ignore_errors=True)
            shutil.copytree(str(onedir_internal), str(dist_internal), dirs_exist_ok=True)

    if not exe_file.exists():
        print(f"Error: Output executable not found at {exe_file}")
        return 1

    print(f"Build successful: {exe_file} ({exe_file.stat().st_size:,} bytes, onedir)")

    # Smoke test the built binary
    print("Testing built binary with --help...")
    test_run = subprocess.run([str(exe_file), "--help"], capture_output=True, text=True)
    if test_run.returncode != 0:
        print(f"Binary smoke test failed (code {test_run.returncode}):\n{test_run.stderr}")
        return test_run.returncode

    print("Binary smoke test passed!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
