"""UI profiles factory."""

from __future__ import annotations

from es0_file_transfer.adapters.uia.profiles.base import UiProfile
from es0_file_transfer.adapters.uia.profiles.internet import INTERNET_PROFILE
from es0_file_transfer.adapters.uia.profiles.intranet import INTRANET_PROFILE


def get_profile(name: str) -> UiProfile:
    if name == "intranet":
        return INTRANET_PROFILE
    return INTERNET_PROFILE
