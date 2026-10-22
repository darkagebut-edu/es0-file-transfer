"""Configuration loader and manager for ES0."""

from __future__ import annotations

import configparser
import os
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from es0_file_transfer.core.errors import Es0Error
from es0_file_transfer.infra.paths import get_default_config_path


class FtcConfig(BaseModel):
    model_config = ConfigDict(extra="ignore")

    program_path: Path = Field(
        default_factory=lambda: Path(r"C:\자료교환클라이언트\FTC_Client_Main.exe")
    )
    profile: str = "internet"
    user_id: str = ""
    user_pw: str = ""


class BehaviorConfig(BaseModel):
    model_config = ConfigDict(extra="ignore")

    window_mode: str = "offscreen"
    keep_running: bool = True
    kill_hung_instance: bool = True
    login_timeout_sec: int = 30
    ui_timeout_sec: int = 15
    download_wait_sec: int = 60


class SendConfig(BaseModel):
    model_config = ConfigDict(extra="ignore")

    title_prefix: str = "망간전송 자동화"
    verify: bool = True


class ReceiveConfig(BaseModel):
    model_config = ConfigDict(extra="ignore")

    max_items: int = 20
    on_conflict: str = "suffix"
    download_dir: Path | None = None


class ClipboardConfig(BaseModel):
    model_config = ConfigDict(extra="ignore")

    max_chars: int = 100000


class AppConfig(BaseModel):
    model_config = ConfigDict(extra="ignore")

    config_source: str = ""
    ftc: FtcConfig = Field(default_factory=FtcConfig)
    behavior: BehaviorConfig = Field(default_factory=BehaviorConfig)
    send: SendConfig = Field(default_factory=SendConfig)
    receive: ReceiveConfig = Field(default_factory=ReceiveConfig)
    clipboard: ClipboardConfig = Field(default_factory=ClipboardConfig)
    warnings: list[str] = Field(default_factory=list)


def find_candidate_config_paths() -> list[Path]:
    """Return ordered list of candidate config paths."""
    candidates: list[Path] = []

    # 1. Environment variable
    env_config = os.environ.get("ES0_FT_CONFIG")
    if env_config:
        candidates.append(Path(env_config).expanduser().resolve())

    # 2. Default app data config
    candidates.append(get_default_config_path())

    # 3. Current working directory config
    candidates.append(Path("config.ini").resolve())

    # 4. Fallback migration locations (legacy rda-file-transfer)
    home = Path.home()
    candidates.append(home / ".gemini" / "config" / "skills" / "rda-file-transfer" / "config.ini")
    candidates.append(home / ".claude" / "skills" / "rda-file-transfer" / "config.ini")

    return candidates


def load_config(
    explicit_path: str | Path | None = None,
    profile_override: str | None = None,
    timeout_override: int | None = None,
) -> AppConfig:
    """Load config from file and environment variables."""
    warnings: list[str] = []
    config_file: Path | None = None

    if explicit_path:
        p = Path(explicit_path).expanduser().resolve()
        if not p.exists():
            raise Es0Error(
                "E_CONFIG", f"Specified config file does not exist: {p}", hint="Check --config path"
            )
        config_file = p
    else:
        for candidate in find_candidate_config_paths():
            if candidate.exists():
                config_file = candidate
                break

    parser = configparser.ConfigParser()
    config_source_str = "defaults"

    if config_file and config_file.exists():
        config_source_str = str(config_file)
        try:
            # Try utf-8 first, fallback to cp949
            try:
                parser.read(config_file, encoding="utf-8")
            except UnicodeDecodeError:
                parser.read(config_file, encoding="cp949")
        except Exception as e:
            raise Es0Error("E_CONFIG", f"Failed to parse config file {config_file}: {e}") from e

    # Build FTC config
    ftc_data: dict[str, Any] = {}
    ftc_sec = (
        parser["ftc"]
        if parser.has_section("ftc")
        else (parser["FTC"] if parser.has_section("FTC") else {})
    )
    for k in ["program_path", "profile", "user_id", "user_pw"]:
        if k in ftc_sec:
            ftc_data[k] = ftc_sec.get(k)

    # Check env vars for ftc
    for k in ["program_path", "profile", "user_id", "user_pw"]:
        env_key = f"ES0_FT_FTC_{k.upper()}"
        if env_key in os.environ:
            ftc_data[k] = os.environ[env_key]

    if profile_override:
        ftc_data["profile"] = profile_override

    # Build Behavior config
    beh_data: dict[str, Any] = {}
    beh_sec = parser["behavior"] if parser.has_section("behavior") else {}
    for k in [
        "window_mode",
        "keep_running",
        "kill_hung_instance",
        "login_timeout_sec",
        "ui_timeout_sec",
        "download_wait_sec",
    ]:
        if k in beh_sec:
            val = beh_sec.get(k)
            if val is not None:
                if k in ("keep_running", "kill_hung_instance"):
                    beh_data[k] = val.lower() in ("true", "1", "yes", "on")
                elif k.endswith("_sec"):
                    try:
                        beh_data[k] = int(val)
                    except ValueError:
                        raise Es0Error(
                            "E_CONFIG", f"Invalid integer for behavior.{k}: {val}"
                        ) from None
                else:
                    beh_data[k] = val

    # Environment variables for behavior
    for k in [
        "window_mode",
        "keep_running",
        "kill_hung_instance",
        "login_timeout_sec",
        "ui_timeout_sec",
        "download_wait_sec",
    ]:
        env_key = f"ES0_FT_BEHAVIOR_{k.upper()}"
        if env_key in os.environ:
            val = os.environ[env_key]
            if k in ("keep_running", "kill_hung_instance"):
                beh_data[k] = val.lower() in ("true", "1", "yes", "on")
            elif k.endswith("_sec"):
                beh_data[k] = int(val)
            else:
                beh_data[k] = val

    if timeout_override is not None:
        if timeout_override < 1 or timeout_override > 600:
            raise Es0Error(
                "E_CONFIG", f"--timeout must be between 1 and 600, got {timeout_override}"
            )
        beh_data["ui_timeout_sec"] = timeout_override

    # Build Send config
    send_data: dict[str, Any] = {}
    send_sec = parser["send"] if parser.has_section("send") else {}
    for k in ["title_prefix", "verify"]:
        if k in send_sec:
            val = send_sec.get(k)
            if val is not None:
                if k == "verify":
                    send_data[k] = val.lower() in ("true", "1", "yes", "on")
                else:
                    send_data[k] = val

    # Build Receive config
    recv_data: dict[str, Any] = {}
    recv_sec = parser["receive"] if parser.has_section("receive") else {}
    for k in ["max_items", "on_conflict", "download_dir"]:
        if k in recv_sec:
            val = recv_sec.get(k)
            if val is not None and val.strip():
                if k == "max_items":
                    try:
                        recv_data[k] = int(val)
                    except ValueError:
                        raise Es0Error(
                            "E_CONFIG", f"Invalid integer for receive.max_items: {val}"
                        ) from None
                elif k == "download_dir":
                    recv_data[k] = Path(val.strip()).expanduser().resolve()
                else:
                    recv_data[k] = val.strip()

    if "download_dir" not in recv_data and "download_dir" in ftc_sec:
        dl_val = ftc_sec.get("download_dir")
        if dl_val and dl_val.strip():
            recv_data["download_dir"] = Path(dl_val.strip()).expanduser().resolve()

    env_recv_dl = os.environ.get("ES0_FT_RECEIVE_DOWNLOAD_DIR")
    if env_recv_dl and env_recv_dl.strip():
        recv_data["download_dir"] = Path(env_recv_dl.strip()).expanduser().resolve()

    # Build Clipboard config
    clip_data: dict[str, Any] = {}
    clip_sec = parser["clipboard"] if parser.has_section("clipboard") else {}
    if "max_chars" in clip_sec:
        clip_val = clip_sec.get("max_chars")
        if clip_val is not None:
            try:
                clip_data["max_chars"] = int(clip_val)
            except ValueError:
                raise Es0Error(
                    "E_CONFIG", f"Invalid integer for clipboard.max_chars: {clip_val}"
                ) from None

    # Validate enums
    profile = ftc_data.get("profile", "internet")
    if profile not in ("internet", "intranet"):
        raise Es0Error(
            "E_CONFIG", f"Invalid profile: '{profile}'. Must be 'internet' or 'intranet'"
        )

    window_mode = beh_data.get("window_mode", "minimized")
    if window_mode not in ("minimized", "offscreen", "normal"):
        raise Es0Error(
            "E_CONFIG",
            f"Invalid window_mode: '{window_mode}'. Must be 'minimized', 'offscreen', or 'normal'",
        )

    on_conflict = recv_data.get("on_conflict", "suffix")
    if on_conflict not in ("suffix", "skip", "overwrite"):
        raise Es0Error(
            "E_CONFIG",
            f"Invalid on_conflict: '{on_conflict}'. Must be 'suffix', 'skip', or 'overwrite'",
        )

    # Collect warnings for unknown sections
    known_sections = {"ftc", "FTC", "behavior", "send", "receive", "clipboard"}
    for sec in parser.sections():
        if sec not in known_sections:
            warnings.append(f"Unknown config section [{sec}]")

    return AppConfig(
        config_source=config_source_str,
        ftc=FtcConfig(**ftc_data),
        behavior=BehaviorConfig(**beh_data),
        send=SendConfig(**send_data),
        receive=ReceiveConfig(**recv_data),
        clipboard=ClipboardConfig(**clip_data),
        warnings=warnings,
    )
