"""Base UI profile definition."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class UiProfile:
    name: str
    login_title_re: str
    main_title_re: str
    main_auto_id: str = "FrmFtcClientMain"
    login_auto_id: str = "FrmLogin"
    send_popup_auto_id: str = "FrmPackFilePop"
    modify_popup_auto_id: str = "FrmModify"
    ribbon_send_to_me: str = "내게 보내기"
    ribbon_clipboard: str = "클립보드 보내기"
    ribbon_modify: str = "정보 변경"
    nav_inbox: str = "받은 파일함"
    nav_sent: str = "보낸 파일함"
    target_network_checkbox: str = "chkNetwork_01"
    desc_required: bool = False
    ui_timeout_sec: int = 15
    login_timeout_sec: int = 30
