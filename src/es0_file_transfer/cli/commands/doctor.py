"""Doctor command CLI handler."""

from __future__ import annotations

import argparse
from pathlib import Path

from es0_file_transfer.core.models import DoctorData
from es0_file_transfer.core.validate import validate_path
from es0_file_transfer.infra.config import AppConfig
from es0_file_transfer.ports.driver import FtcDriver
from es0_file_transfer.services.doctor_service import DoctorService


def register(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--dump-ui", help="File path to save dumped UI control tree")


def execute(
    args: argparse.Namespace, config: AppConfig, driver: FtcDriver | None = None
) -> DoctorData:
    dump_path: Path | None = None
    if getattr(args, "dump_ui", None):
        dump_path = validate_path(args.dump_ui, field_name="--dump-ui", must_exist=False)

    service = DoctorService(config=config, driver=driver)
    return service.execute(dump_ui_path=dump_path)
