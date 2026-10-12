"""Schema command implementation."""

from __future__ import annotations

import argparse
from typing import Any

from pydantic import BaseModel

from es0_file_transfer.core.models import (
    ClipboardData,
    DoctorData,
    ErrorEnvelope,
    HistoryData,
    ReceiveData,
    SendData,
    SettingsData,
    SetupConfigData,
    SuccessEnvelope,
    VersionData,
)

COMMAND_MODELS: dict[str, type[BaseModel]] = {
    "send": SendData,
    "receive": ReceiveData,
    "clipboard": ClipboardData,
    "settings": SettingsData,
    "history": HistoryData,
    "doctor": DoctorData,
    "setup": SetupConfigData,
    "version": VersionData,
}


def register(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("target_command", nargs="?", help="Command name to inspect JSON schema")


def execute(args: argparse.Namespace) -> dict[str, Any]:
    cmd = getattr(args, "target_command", None)
    if cmd:
        if cmd in COMMAND_MODELS:
            return COMMAND_MODELS[cmd].model_json_schema()
        return {"error": f"Unknown command '{cmd}'"}

    return {
        "commands": list(COMMAND_MODELS.keys()),
        "success_envelope": SuccessEnvelope.model_json_schema(),
        "error_envelope": ErrorEnvelope.model_json_schema(),
    }
