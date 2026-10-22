"""Release and packaging script for ES0-file-transfer intranet deployment."""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DIST_DIR = ROOT_DIR / "dist"
WHEELS_DIR = DIST_DIR / "wheels"
PACKAGE_NAME = "es0-file-transfer-intranet-pkg"
ZIP_PATH = DIST_DIR / f"{PACKAGE_NAME}.zip"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    print("========================================================")
    print("  ES0-file-transfer 업무망 패키징 (Release Pipeline)")
    print("========================================================")

    DIST_DIR.mkdir(parents=True, exist_ok=True)
    WHEELS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Build wheel and sdist
    print("\n[1/5] Building Python package wheel and sdist...")
    subprocess.run(["uv", "build"], cwd=str(ROOT_DIR), check=True)

    # 2. Build standalone binary if not exists or source changed
    exe_file = DIST_DIR / "es0-file-transfer.exe"
    rebuild_binary = "--rebuild-binary" in sys.argv
    if not rebuild_binary and exe_file.exists():
        exe_mtime = exe_file.stat().st_mtime
        for src_f in (ROOT_DIR / "src").rglob("*.py"):
            if src_f.stat().st_mtime > exe_mtime:
                rebuild_binary = True
                print(f"[2/5] Source file {src_f.name} is newer than binary. Rebuilding...")
                break

    if not exe_file.exists() or rebuild_binary:
        print("\n[2/5] Building standalone binary es0-file-transfer.exe...")
        subprocess.run(
            [sys.executable, str(ROOT_DIR / "scripts" / "build.py")],
            cwd=str(ROOT_DIR),
            check=True,
        )
    else:
        print(f"\n[2/5] Using up-to-date binary: {exe_file} ({exe_file.stat().st_size:,} bytes)")

    # 3. Ensure offline dependency wheels
    print("\n[3/5] Verifying dependency wheels in dist/wheels...")
    # Remove old project wheels in wheels dir and copy latest project wheel
    for old_whl in WHEELS_DIR.glob("es0_file_transfer-*.whl"):
        old_whl.unlink()
    for whl in sorted(DIST_DIR.glob("es0_file_transfer-*.whl"), key=lambda p: p.stat().st_mtime):
        shutil.copy2(str(whl), str(WHEELS_DIR / whl.name))

    # Download dependencies if not already present
    existing_dep_wheels = list(WHEELS_DIR.glob("pydantic-*.whl"))
    if not existing_dep_wheels:
        needed_packages = ["pydantic>=2.7.0", "pywinauto>=0.6.8", "pywin32>=306"]
        if shutil.which("uv"):
            cmd_download = [
                "uv",
                "run",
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

    # 4. Prepare staging tree
    print("\n[4/5] Staging files for intranet packaging...")
    staging_dir = DIST_DIR / "staging" / PACKAGE_NAME
    if staging_dir.exists():
        shutil.rmtree(str(staging_dir))
    staging_dir.mkdir(parents=True, exist_ok=True)

    # Copy root files
    files_to_copy = [
        "OPENCODE_PROMPT.md",
        "config.ini.template",
        "install.bat",
        "install.ps1",
        "INTRANET_README.md",
        "README.md",
        "LICENSE",
        "THIRD_PARTY_NOTICES.txt",
        "pyproject.toml",
        "uv.lock",
    ]
    for fn in files_to_copy:
        src = ROOT_DIR / fn
        if src.exists():
            shutil.copy2(str(src), str(staging_dir / fn))

    # Copy binary and _internal runtime directory (for --onedir builds)
    shutil.copy2(str(exe_file), str(staging_dir / "es0-file-transfer.exe"))
    internal_dir = DIST_DIR / "_internal"
    if not internal_dir.exists():
        internal_dir = DIST_DIR / "es0-file-transfer" / "_internal"
    if internal_dir.exists():
        shutil.copytree(str(internal_dir), str(staging_dir / "_internal"), dirs_exist_ok=True)

    # Copy directories
    shutil.copytree(str(ROOT_DIR / "skill"), str(staging_dir / "skill"), dirs_exist_ok=True)
    shutil.copytree(
        str(ROOT_DIR / "src"),
        str(staging_dir / "src"),
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"),
        dirs_exist_ok=True,
    )
    shutil.copytree(str(WHEELS_DIR), str(staging_dir / "wheels"), dirs_exist_ok=True)

    # Generate SHA256SUMS.txt
    print("Generating SHA256 checksums...")
    checksum_lines: list[str] = []
    for p in sorted(staging_dir.rglob("*")):
        if p.is_file():
            rel_path = p.relative_to(staging_dir).as_posix()
            digest = sha256_file(p)
            checksum_lines.append(f"{digest}  {rel_path}\n")

    sums_path = staging_dir / "SHA256SUMS.txt"
    sums_path.write_text("".join(checksum_lines), encoding="utf-8")

    # 5. Create ZIP archive
    print(f"\n[5/5] Compressing package into {ZIP_PATH}...")
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()

    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for p in sorted(staging_dir.rglob("*")):
            if p.is_file():
                arcname = f"{PACKAGE_NAME}/{p.relative_to(staging_dir).as_posix()}"
                zf.write(p, arcname)

    zip_digest = sha256_file(ZIP_PATH)
    (DIST_DIR / f"{PACKAGE_NAME}.zip.sha256").write_text(
        f"{zip_digest}  {ZIP_PATH.name}\n", encoding="utf-8"
    )

    # Clean up staging
    shutil.rmtree(str(DIST_DIR / "staging"), ignore_errors=True)

    print("\n========================================================")
    print("  패키징 완료 (Packaging Complete)")
    print("========================================================")
    print(f"  Archive: {ZIP_PATH}")
    print(f"  Size   : {ZIP_PATH.stat().st_size:,} bytes")
    print(f"  SHA256 : {zip_digest}")
    print("========================================================")
    return 0


if __name__ == "__main__":
    sys.exit(main())
