"""Release and packaging script for ES0-file-transfer unified intranet development kit."""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
import tomllib
import zipfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DIST_DIR = ROOT_DIR / "dist"
WHEELS_DIR = DIST_DIR / "wheels"
PACKAGE_NAME = "es0-file-transfer-dev"


def get_project_version() -> str:
    pyproject = tomllib.loads((ROOT_DIR / "pyproject.toml").read_text(encoding="utf-8"))
    return str(pyproject["project"]["version"])


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    version = get_project_version()
    zip_name = f"es0-file-transfer-{version}-dev-kit.zip"
    zip_path = DIST_DIR / zip_name

    print("========================================================")
    print(f"  ES0-file-transfer v{version} 업무망 단일 개발용 파일셋 패키징")
    print("========================================================")

    DIST_DIR.mkdir(parents=True, exist_ok=True)
    WHEELS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Download all offline runtime, editable-build, and dev/test wheels for Python 3.12 (win_amd64)
    print("\n[1/3] Collecting offline runtime + editable build + dev wheels...")
    needed_packages = [
        "editables",
        "hatchling",
        "pydantic>=2.7.0",
        "pywinauto>=0.6.8",
        "pywin32>=306",
        "pytest>=8.0.0",
        "pytest-cov>=4.0.0",
        "ruff>=0.4.0",
        "mypy>=1.10.0",
        "types-pywin32>=306",
        "pyinstaller",
    ]
    if shutil.which("uv"):
        cmd_download = [
            "uv",
            "run",
            "--no-project",
            "--with",
            "pip",
            "python",
            "-m",
            "pip",
            "download",
            "-d",
            str(WHEELS_DIR),
            *needed_packages,
        ]
    else:
        cmd_download = [
            sys.executable,
            "-m",
            "pip",
            "download",
            "-d",
            str(WHEELS_DIR),
            *needed_packages,
        ]
    subprocess.run(cmd_download, cwd=str(ROOT_DIR), check=True)

    # Ensure no pre-built es0_file_transfer wheel is inside wheels/ so `pip install -e .` always links src/
    for self_whl in WHEELS_DIR.glob("es0_file_transfer-*.whl"):
        self_whl.unlink()

    # 2. Prepare clean staging tree (Pure Python source + offline wheels + 1-click installer)
    print("\n[2/3] Staging unified development kit tree...")
    staging_dir = DIST_DIR / "staging" / PACKAGE_NAME
    if staging_dir.exists():
        shutil.rmtree(str(staging_dir))
    staging_dir.mkdir(parents=True, exist_ok=True)

    files_to_copy = [
        "AGENTS.md",
        "CLAUDE.md",
        "GEMINI.md",
        "CHANGELOG.md",
        "OPENCODE_PROMPT.md",
        "INTRANET_README.md",
        "README.md",
        "config.ini.template",
        "install.bat",
        "install.ps1",
        "LICENSE",
        "THIRD_PARTY_NOTICES.txt",
        "pyproject.toml",
        "uv.lock",
        "uv.toml",
        ".gitignore",
        ".gitattributes",
    ]
    for fn in files_to_copy:
        src = ROOT_DIR / fn
        if src.exists():
            shutil.copy2(str(src), str(staging_dir / fn))

    ignore_cache = shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo", "old")
    for folder_name in ["src", "tests", "docs", "scripts", "skill"]:
        src_folder = ROOT_DIR / folder_name
        if src_folder.exists():
            shutil.copytree(
                str(src_folder),
                str(staging_dir / folder_name),
                ignore=ignore_cache,
                dirs_exist_ok=True,
            )
    shutil.copytree(str(WHEELS_DIR), str(staging_dir / "wheels"), dirs_exist_ok=True)

    # Generate SHA256SUMS.txt
    checksum_lines: list[str] = []
    for p in sorted(staging_dir.rglob("*")):
        if p.is_file():
            rel_path = p.relative_to(staging_dir).as_posix()
            digest = sha256_file(p)
            checksum_lines.append(f"{digest}  {rel_path}\n")
    (staging_dir / "SHA256SUMS.txt").write_text("".join(checksum_lines), encoding="utf-8")

    # 3. Create single ZIP archive
    print(f"\n[3/3] Compressing into single archive: {zip_path}...")
    if zip_path.exists():
        zip_path.unlink()

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for p in sorted(staging_dir.rglob("*")):
            if p.is_file():
                arcname = f"{PACKAGE_NAME}/{p.relative_to(staging_dir).as_posix()}"
                zf.write(p, arcname)

    zip_digest = sha256_file(zip_path)

    # Clean up intermediate staging/wheels and move any old bundles in dist/ to dist/old/
    shutil.rmtree(str(DIST_DIR / "staging"), ignore_errors=True)
    shutil.rmtree(str(WHEELS_DIR), ignore_errors=True)
    old_dir = DIST_DIR / "old"
    old_dir.mkdir(parents=True, exist_ok=True)
    for item in DIST_DIR.iterdir():
        if item.name in ("es0-file-transfer.exe", "_internal", "old", zip_name):
            continue
        dest = old_dir / item.name
        if dest.exists():
            if dest.is_dir():
                shutil.rmtree(str(dest), ignore_errors=True)
            else:
                dest.unlink(missing_ok=True)
        shutil.move(str(item), str(dest))

    print("\n========================================================")
    print("  단일 개발용 파일셋 패키징 완료")
    print("========================================================")
    print(f"  Archive: {zip_path} ({zip_path.stat().st_size:,} bytes)")
    print(f"  SHA256 : {zip_digest}")
    print("========================================================")
    return 0


if __name__ == "__main__":
    sys.exit(main())
