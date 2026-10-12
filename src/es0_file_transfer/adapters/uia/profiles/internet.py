"""Internet network profile."""

from __future__ import annotations

from es0_file_transfer.adapters.uia.profiles.base import UiProfile

INTERNET_PROFILE = UiProfile(
    name="internet",
    login_title_re=r"인터넷망 로그인",
    main_title_re=r".+ 님의 인터넷망 자료전송",
    main_auto_id="FrmFtcClientMain",
    login_auto_id="FrmLogin",
    send_popup_auto_id="FrmPackFilePop",
    modify_popup_auto_id="FrmModify",
    ribbon_send_to_me="내게 보내기",
    ribbon_clipboard="클립보드 보내기",
    ribbon_modify="정보 변경",
    nav_inbox="받은 파일함",
    nav_sent="보낸 파일함",
    target_network_checkbox="chkNetwork_01",
    desc_required=False,
)
