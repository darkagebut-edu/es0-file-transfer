"""Clipboard command CLI handler."""

from __future__ import annotations

import argparse

from es0_file_transfer.core.errors import Es0Error
from es0_file_transfer.core.models import ClipboardData
from es0_file_transfer.core.validate import validate_path, validate_string
from es0_file_transfer.infra.config import AppConfig
from es0_file_transfer.ports.driver import FtcDriver
from es0_file_transfer.services.clipboard_service import ClipboardService


def register(parser: argparse.ArgumentParser) -> None:
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--text", help="Text to copy and send")
    group.add_argument("--text-file", help="Path to text file to read and send")
    group.add_argument("--from-os", action="store_true", help="Send current OS clipboard content")
    parser.add_argument(
        "--dry-run", action="store_true", help="Calculate clipboard payload without sending"
    )


def execute(args: argparse.Namespace, config: AppConfig, driver: FtcDriver) -> ClipboardData:
    text = None
    text_file = None
    if args.text is not None:
        # validate_string allowing newlines and tabs
        text = validate_string(args.text, field_name="--text", allow_newlines=True, allow_tabs=True)
        if len(text) > config.clipboard.max_chars:
            raise Es0Error(
                "E_INPUT", f"Clipboard text exceeds max_chars ({config.clipboard.max_chars})"
            )
    elif args.text_file is not None:
        text_file = validate_path(args.text_file, field_name="--text-file", must_exist=True)

    dry_run = getattr(args, "dry_run", False)
    service = ClipboardService(driver)
    return service.execute(
        text=text,
        text_file=text_file,
        from_os=args.from_os,
        dry_run=dry_run,
    )
