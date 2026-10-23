"""Intranet network profile.

Verified against real 업무망 망간전송SW (FTC_Client_Main.exe) UI on 2026-10-23.
Inherits all shared DevExpress WinForms AutomationIds from INTERNET_PROFILE via
dataclasses.replace() and overrides intranet-specific window titles and rules.
"""

from __future__ import annotations

import dataclasses

from es0_file_transfer.adapters.uia.profiles.internet import INTERNET_PROFILE

INTRANET_PROFILE = dataclasses.replace(
    INTERNET_PROFILE,
    name="intranet",
    login_title_re=r"(업무망|망간\s*자료전송)\s*로그인",
    main_title_re=r".+ 님의 업무망 자료전송",
    desc_required=True,
)
