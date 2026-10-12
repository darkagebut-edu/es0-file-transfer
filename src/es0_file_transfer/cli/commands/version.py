"""Version command implementation."""

from __future__ import annotations

import argparse
import importlib.metadata
import sys

from es0_file_transfer.core.models import VersionData


def register(parser: argparse.ArgumentParser) -> None:
    pass


def execute(args: argparse.Namespace) -> VersionData:
    try:
        ver = importlib.metadata.version("es0-file-transfer")
    except Exception:
        ver = "0.1.0"

    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    return VersionData(
        version=ver,
        commit="unknown",
        built_at="2026-10-12T00:00:00+09:00",
        python=py_ver,
    )
