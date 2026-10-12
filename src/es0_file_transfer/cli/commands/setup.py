"""Setup command CLI handler."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from es0_file_transfer.core.errors import Es0Error
from es0_file_transfer.core.validate import validate_path
from es0_file_transfer.services.setup_service import SetupService


def register(parser: argparse.ArgumentParser) -> None:
    sub = parser.add_subparsers(dest="setup_action", required=True)

    cfg_p = sub.add_parser("config", help="Create or configure config.ini")
    cfg_p.add_argument(
        "--auto-detect", action="store_true", default=True, help="Auto-detect FTC executable"
    )
    cfg_p.add_argument("--program-path", help="Direct path to FTC executable")
    cfg_p.add_argument(
        "--profile", choices=["internet", "intranet"], default="internet", help="Target profile"
    )
    cfg_p.add_argument("--dry-run", action="store_true", help="Preview config creation")

    inst_p = sub.add_parser("install", help="Install skill and permissions into harness")
    inst_p.add_argument(
        "--target",
        choices=["antigravity", "claude", "opencode", "all"],
        default="antigravity",
        help="Target harness to install into",
    )
    inst_p.add_argument("--dry-run", action="store_true", help="Preview skill installation")


def execute(args: argparse.Namespace) -> Any:
    service = SetupService()
    dry_run = getattr(args, "dry_run", False)

    if args.setup_action == "config":
        prog_path: Path | None = None
        if getattr(args, "program_path", None):
            prog_path = validate_path(
                args.program_path, field_name="--program-path", must_exist=True
            )

        return service.setup_config(
            auto_detect=args.auto_detect,
            program_path=prog_path,
            profile=args.profile,
            dry_run=dry_run,
        )
    elif args.setup_action == "install":
        return service.setup_install(
            target=args.target,
            dry_run=dry_run,
        )
    else:
        raise Es0Error("E_INPUT", f"Unknown setup action: {args.setup_action}")
