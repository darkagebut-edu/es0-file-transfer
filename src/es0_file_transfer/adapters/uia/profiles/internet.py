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
    # Window class names
    main_window_class="FrmFtcClientMain",
    login_window_class="FrmLogin",
    send_popup_class="FrmPackFilePop",
    modify_popup_class="FrmModify",
    # Main window & detail panel control automation IDs
    ribbon_auto_id="ribbonControl",
    nav_menu_auto_id="nbcLeftMenu",
    refresh_btn_auto_id="btnRefresh",
    inbox_grid_auto_id="packListGridControl",
    detail_panel_auto_id="UcPackFileInfo",
    attachment_grid_auto_id="gridAttachFileList",
    title_label_auto_id="labelTitle",
    send_date_label_auto_id="labelSendDate",
    sender_label_auto_id="labelSendName",
    attachment_count_label_auto_id="labelAttatchFile",
    inbox_summary_label_auto_id="lblFileInfo",
    download_all_btn_auto_id="btnAllDownload",
    # Send popup control automation IDs
    send_title_input_auto_id="txtTitle",
    send_desc_input_auto_id="txtText",
    send_file_open_btn_auto_id="btnFileOpenDialog",
    send_file_count_label_auto_id="lbFileCount",
    send_attachment_grid_auto_id="gridAttachFile",
    send_execute_btn_auto_id="btnSend",
    # Login window control automation IDs
    login_id_input_auto_id="idTextEdit",
    login_pw_input_auto_id="passTextEdit",
    login_button_auto_id="loginLabelControl",
    # Settings (FrmModify) popup control automation IDs
    settings_tab_ctrl_auto_id="tabCtrlModify",
    settings_tab_session_name="세션",
    settings_tab_download_name="경로",
    settings_session_timeout_auto_id="txtSessionTimeout",
    settings_download_path_auto_id="file_download_path",
    settings_save_btn_auto_id="save",
    settings_cancel_btn_auto_id="cancel",
)
