"""Settings command CLI handler."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from es0_file_transfer.core.errors import Es0Error
from es0_file_transfer.core.validate import validate_path
from es0_file_transfer.infra.config import AppConfig
from es0_file_transfer.ports.driver import FtcDriver
from es0_file_transfer.services.settings_service import SettingsService


def register(parser: argparse.ArgumentParser) -> None:
    sub = parser.add_subparsers(dest="settings_action", required=True)
    sub.add_parser("get", help="Get FTC client settings")

    set_p = sub.add_parser("set", help="Set FTC client settings")
    set_p.add_argument("--download-dir", help="New download directory path")
    set_p.add_argument("--session-timeout", type=int, help="Session timeout in minutes (1..999)")
    set_p.add_argument(
        "--dry-run", action="store_true", help="Preview settings changes without applying"
    )


def execute(args: argparse.Namespace, config: AppConfig, driver: FtcDriver) -> Any:
    service = SettingsService(driver)
    if args.settings_action == "get":
        return service.get()
    elif args.settings_action == "set":
        download_dir: Path | None = None
        if getattr(args, "download_dir", None):
            download_dir = validate_path(
                args.download_dir, field_name="--download-dir", must_exist=False
            )

        session_timeout: int | None = getattr(args, "session_timeout", None)
        if session_timeout is not None and (session_timeout < 1 or session_timeout > 999):
            raise Es0Error("E_INPUT", "--session-timeout must be between 1 and 999")

        dry_run = getattr(args, "dry_run", False)
        return service.set(
            download_dir=download_dir,
            session_timeout=session_timeout,
            dry_run=dry_run,
        )
    else:
        raise Es0Error("E_INPUT", f"Unknown settings action: {args.settings_action}")
