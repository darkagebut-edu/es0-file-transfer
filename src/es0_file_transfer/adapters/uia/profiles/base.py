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

    # Window class names (non-generic form identifiers for process/window detection)
    main_window_class: str = "FrmFtcClientMain"
    login_window_class: str = "FrmLogin"
    send_popup_class: str = "FrmPackFilePop"
    modify_popup_class: str = "FrmModify"

    # Main window & detail panel (UcPackFileInfo) control automation IDs
    ribbon_auto_id: str = "ribbonControl"
    nav_menu_auto_id: str = "nbcLeftMenu"
    refresh_btn_auto_id: str = "btnRefresh"
    inbox_grid_auto_id: str = "packListGridControl"
    detail_panel_auto_id: str = "UcPackFileInfo"
    attachment_grid_auto_id: str = "gridAttachFileList"
    title_label_auto_id: str = "labelTitle"
    send_date_label_auto_id: str = "labelSendDate"
    sender_label_auto_id: str = "labelSendName"
    attachment_count_label_auto_id: str = "labelAttatchFile"
    inbox_summary_label_auto_id: str = "lblFileInfo"
    download_all_btn_auto_id: str = "btnAllDownload"

    # Send popup (FrmPackFilePop) control automation IDs
    send_title_input_auto_id: str = "txtTitle"
    send_desc_input_auto_id: str = "txtText"
    send_file_open_btn_auto_id: str = "btnFileOpenDialog"
    send_file_count_label_auto_id: str = "lbFileCount"
    send_attachment_grid_auto_id: str = "gridAttachFile"
    send_execute_btn_auto_id: str = "btnSend"

    # Login window (FrmLogin) control automation IDs
    login_id_input_auto_id: str = "idTextEdit"
    login_pw_input_auto_id: str = "passTextEdit"
    login_button_auto_id: str = "loginLabelControl"

    # Settings popup (FrmModify) control automation IDs and tab names
    settings_tab_ctrl_auto_id: str = "tabCtrlModify"
    settings_tab_session_name: str = "세션"
    settings_tab_download_name: str = "경로"
    settings_session_timeout_auto_id: str = "txtSessionTimeout"
    settings_download_path_auto_id: str = "file_download_path"
    settings_save_btn_auto_id: str = "save"
    settings_cancel_btn_auto_id: str = "cancel"
