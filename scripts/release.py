"""Release and packaging script for ES0-file-transfer intranet deployment (Runtime + Full Dev Suite)."""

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
PACKAGE_NAME = "es0-file-transfer-intranet-pkg"


def get_project_version() -> str:
    pyproject = tomllib.loads((ROOT_DIR / "pyproject.toml").read_text(encoding="utf-8"))
    return str(pyproject["project"]["version"])


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def build_versioned_prompt_text(version: str, zip_name: str) -> str:
    template_path = ROOT_DIR / "OPENCODE_PROMPT.md"
    base_text = template_path.read_text(encoding="utf-8") if template_path.exists() else ""
    header = (
        f"# ES0-file-transfer v{version} 업무망(Intranet) 에이전트 설치 및 자체 개발·디버깅 프롬프트\n\n"
        f"- **대상 패키지 파일**: `{zip_name}` (실행 바이너리 + 전체 원본 소스 `src/`, `tests/`, `docs/`, `scripts/` + 오프라인 개발 휠 `wheels/` 포함)\n"
        f"- **대상 버전**: `v{version}`\n\n"
    )
    lines = base_text.splitlines()
    body = "\n".join(lines[1:]) if lines and lines[0].startswith("# ") else base_text
    body = body.replace(
        "`es0-file-transfer*intranet*.zip`",
        f"`{zip_name}` (또는 `es0-file-transfer*intranet*.zip`)",
    )
    return header + body.lstrip("\n") + "\n"


def main() -> int:
    version = get_project_version()
    zip_name = f"es0-file-transfer-{version}-intranet-bundle.zip"
    zip_path = DIST_DIR / zip_name
    prompt_path = DIST_DIR / f"es0-file-transfer-{version}-install-prompt.md"

    print("========================================================")
    print(f"  ES0-file-transfer v{version} 업무망 풀소스+바이너리 패키징")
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

    # 3. Ensure offline dependency wheels (Runtime + Dev/Test/Build wheels for intranet development)
    print("\n[3/5] Verifying runtime & dev dependency wheels in dist/wheels...")
    for old_whl in WHEELS_DIR.glob("es0_file_transfer-*.whl"):
        old_whl.unlink()
    for whl in sorted(DIST_DIR.glob("es0_file_transfer-*.whl"), key=lambda p: p.stat().st_mtime):
        shutil.copy2(str(whl), str(WHEELS_DIR / whl.name))

    needed_packages = [
        "pydantic>=2.7.0",
        "pywinauto>=0.6.8",
        "pywin32>=306",
        "hatchling",
        "pytest>=8.0.0",
        "ruff>=0.4.0",
        "pyinstaller",
    ]
    has_dev_wheels = bool(list(WHEELS_DIR.glob("pytest-*.whl"))) and bool(
        list(WHEELS_DIR.glob("hatchling-*.whl"))
    )
    if not has_dev_wheels:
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

    # 4. Prepare staging tree (Full repository source + binary + offline wheels)
    print("\n[4/5] Staging full source code, tests, docs, scripts, and binaries...")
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
        "config.ini.template",
        "install.bat",
        "install.ps1",
        "INTRANET_README.md",
        "README.md",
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

    # Write versioned prompt file both in dist/ and inside the package
    prompt_content = build_versioned_prompt_text(version, zip_name)
    prompt_path.write_text(prompt_content, encoding="utf-8")
    (staging_dir / "OPENCODE_PROMPT.md").write_text(prompt_content, encoding="utf-8")

    # Copy binary and _internal runtime directory (for --onedir builds)
    shutil.copy2(str(exe_file), str(staging_dir / "es0-file-transfer.exe"))
    internal_dir = DIST_DIR / "_internal"
    if not internal_dir.exists():
        internal_dir = DIST_DIR / "es0-file-transfer" / "_internal"
    if internal_dir.exists():
        shutil.copytree(str(internal_dir), str(staging_dir / "_internal"), dirs_exist_ok=True)

    # Copy all source, test, doc, script, skill, and wheel directories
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
    print(f"\n[5/5] Compressing full package into {zip_path}...")
    if zip_path.exists():
        zip_path.unlink()

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for p in sorted(staging_dir.rglob("*")):
            if p.is_file():
                arcname = f"{PACKAGE_NAME}/{p.relative_to(staging_dir).as_posix()}"
                zf.write(p, arcname)

    zip_digest = sha256_file(zip_path)

    # Clean up intermediate staging/build artifacts in dist/ so dist/ stays clean
    shutil.rmtree(str(DIST_DIR / "staging"), ignore_errors=True)
    shutil.rmtree(str(DIST_DIR / "es0-file-transfer"), ignore_errors=True)
    shutil.rmtree(str(WHEELS_DIR), ignore_errors=True)
    for leftover in [
        *DIST_DIR.glob("*.whl"),
        *DIST_DIR.glob("*.tar.gz"),
        *DIST_DIR.glob("*.sha256"),
    ]:
        leftover.unlink(missing_ok=True)

    print("\n========================================================")
    print("  패키징 완료 (Full Source + Dev + Binary Package)")
    print("========================================================")
    print(f"  Archive: {zip_path} ({zip_path.stat().st_size:,} bytes)")
    print(f"  Prompt : {prompt_path} ({prompt_path.stat().st_size:,} bytes)")
    print(f"  SHA256 : {zip_digest}")
    print("========================================================")
    return 0


if __name__ == "__main__":
    sys.exit(main())
