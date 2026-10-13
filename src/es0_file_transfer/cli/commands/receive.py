"""Receive command CLI handler."""

from __future__ import annotations

import argparse
from pathlib import Path

from es0_file_transfer.core.errors import Es0Error
from es0_file_transfer.core.models import ReceiveData
from es0_file_transfer.core.selection import SelectionFilter
from es0_file_transfer.core.validate import (
    validate_id,
    validate_path,
    validate_regex,
    validate_string,
    validate_time_range,
)
from es0_file_transfer.infra.config import AppConfig
from es0_file_transfer.ports.driver import FtcDriver
from es0_file_transfer.services.receive_service import ReceiveService


def register(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--dest",
        required=False,
        default=None,
        help="Destination directory for received files (default: FTC client download dir)",
    )
    parser.add_argument(
        "--since", help="Since date/time (ISO 8601: YYYY-MM-DD or YYYY-MM-DDTHH:MM[:SS])"
    )
    parser.add_argument(
        "--until", help="Until date/time (ISO 8601: YYYY-MM-DD or YYYY-MM-DDTHH:MM[:SS])"
    )
    parser.add_argument("--name-regex", help="Regular expression pattern to filter file names")
    parser.add_argument("--title-contains", help="Substring filter for post title")
    parser.add_argument(
        "--id", action="append", dest="ids", help="post_id or file_id to download (repeatable)"
    )
    parser.add_argument(
        "--max", type=int, help="Maximum number of files to download (default: from config or 20)"
    )
    parser.add_argument(
        "--on-conflict",
        choices=["suffix", "skip", "overwrite"],
        help="Conflict resolution policy when file exists in dest",
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="List candidates without downloading"
    )


def execute(args: argparse.Namespace, config: AppConfig, driver: FtcDriver) -> ReceiveData:
    dest_path: Path | None = None
    if args.dest is not None:
        dest_path = validate_path(args.dest, field_name="--dest", must_exist=False)
        for p in [dest_path, *dest_path.parents]:
            if p.is_file():
                raise Es0Error(
                    "E_INPUT",
                    f"--dest must be a directory path, but '{p}' is an existing file",
                    hint="Specify a valid directory path for --dest",
                )

    since_dt, until_dt = validate_time_range(args.since, args.until)

    name_re = (
        validate_regex(args.name_regex, field_name="--name-regex") if args.name_regex else None
    )

    title_contains = (
        validate_string(args.title_contains, field_name="--title-contains")
        if args.title_contains
        else None
    )

    ids = None
    if args.ids:
        ids = [validate_id(i, field_name="--id") for i in args.ids]

    filter_rule = SelectionFilter(
        since=since_dt,
        until=until_dt,
        name_regex=name_re,
        title_contains=title_contains,
        ids=ids,
    )

    max_items = args.max if args.max is not None else config.receive.max_items
    on_conflict = args.on_conflict if args.on_conflict is not None else config.receive.on_conflict
    dry_run = getattr(args, "dry_run", False)

    service = ReceiveService(driver)
    return service.execute(
        dest=dest_path,
        filter_rule=filter_rule,
        max_items=max_items,
        on_conflict=on_conflict,
        dry_run=dry_run,
    )
