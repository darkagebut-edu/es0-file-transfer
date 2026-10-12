"""History command CLI handler."""

from __future__ import annotations

import argparse

from es0_file_transfer.core.models import HistoryData
from es0_file_transfer.core.validate import validate_string, validate_time_range
from es0_file_transfer.infra.config import AppConfig
from es0_file_transfer.ports.driver import FtcDriver
from es0_file_transfer.services.history_service import HistoryService


def register(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--limit", type=int, default=10, help="Maximum number of items to show (default: 10)"
    )
    parser.add_argument("--since", help="Since date/time (ISO 8601)")
    parser.add_argument("--until", help="Until date/time (ISO 8601)")
    parser.add_argument("--title-contains", help="Substring filter for post title")


def execute(args: argparse.Namespace, config: AppConfig, driver: FtcDriver) -> HistoryData:
    since_dt, until_dt = validate_time_range(args.since, getattr(args, "until", None))
    title_contains = (
        validate_string(args.title_contains, field_name="--title-contains")
        if args.title_contains
        else None
    )

    service = HistoryService(driver)
    return service.execute(
        limit=args.limit,
        since=since_dt,
        until=until_dt,
        title_contains=title_contains,
    )
