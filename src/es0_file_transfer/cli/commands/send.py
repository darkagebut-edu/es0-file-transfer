"""Send command CLI handler."""

from __future__ import annotations

import argparse
from pathlib import Path

from es0_file_transfer.core.models import SendData
from es0_file_transfer.core.validate import sanitize_desc, validate_path, validate_string
from es0_file_transfer.infra.config import AppConfig
from es0_file_transfer.ports.driver import FtcDriver
from es0_file_transfer.services.send_service import SendService


def register(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("paths", nargs="+", help="Files or directories to send")
    parser.add_argument("--title", help="TX_ID title prefix (default: 망간전송 자동화)")
    parser.add_argument("--desc", help="1-line description")
    parser.add_argument("--no-verify", action="store_true", help="Skip sent mailbox verification")
    parser.add_argument(
        "--dry-run", action="store_true", help="Calculate send plan without UI automation"
    )


def execute(args: argparse.Namespace, config: AppConfig, driver: FtcDriver) -> SendData:
    validated_paths: list[Path] = []
    for p_str in args.paths:
        validated_paths.append(validate_path(p_str, field_name="path", must_exist=True))

    title_prefix = config.send.title_prefix
    if args.title:
        title_prefix = validate_string(args.title, field_name="--title")

    desc = sanitize_desc(args.desc) if args.desc else None
    verify = not args.no_verify and config.send.verify
    dry_run = getattr(args, "dry_run", False)

    service = SendService(driver)
    return service.execute(
        paths=validated_paths,
        title_prefix=title_prefix,
        desc=desc,
        verify=verify,
        dry_run=dry_run,
    )
