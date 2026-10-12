"""Pywinauto UIA driver implementation for FTC client."""

from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Any

import win32con
import win32gui
import win32process
from pywinauto import Application

from es0_file_transfer.adapters.uia.profiles import get_profile
from es0_file_transfer.adapters.uia.profiles.base import UiProfile
from es0_file_transfer.adapters.uia.session import ensure_ftc_session
from es0_file_transfer.adapters.uia.win32 import (
    click_uia_screentoclient,
    handle_modal_popups,
    post_click_hwnd,
    set_devexpress_text,
)
from es0_file_transfer.core.approval import map_approval_status
from es0_file_transfer.core.errors import Es0Error
from es0_file_transfer.core.ids import compute_post_id
from es0_file_transfer.infra.config import AppConfig
from es0_file_transfer.ports.driver import (
    Attachment,
    FtcSettings,
    InboxPost,
    SentPost,
    SessionInfo,
)


def find_child(
    parent: Any,
    auto_id: str | None = None,
    name: str | None = None,
    control_type: str | None = None,
) -> Any:
    """Find descendant element matching criteria safely across WindowSpecification or UIAWrapper."""
    descendants: list[Any] = []
    try:
        descendants = list(parent.descendants())
    except Exception:
        pass
    for c in descendants:
        info = getattr(c, "element_info", None)
        if not info:
            continue
        if auto_id and getattr(info, "automation_id", None) == auto_id:
            return c
        if name and name in (getattr(info, "name", None) or ""):
            return c
        if control_type and getattr(info, "control_type", None) == control_type:
            return c
    return None


class UiaFtcDriver:
    """Production driver interacting with FTC client via PyWinAuto UIA."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.profile: UiProfile = get_profile(config.ftc.profile)
        self.app: Application | None = None
        self.main_hwnd: int = 0
        self.session_info: SessionInfo | None = None

    def ensure_session(self) -> SessionInfo:
        app, main_hwnd, session_info = ensure_ftc_session(self.config, self.profile)
        self.app = app
        self.main_hwnd = main_hwnd
        self.session_info = session_info
        return session_info

    def _get_app(self) -> Application:
        if not self.app or not self.main_hwnd or not win32gui.IsWindow(self.main_hwnd):
            self.ensure_session()
        assert self.app is not None
        return self.app

    def _get_main_window(self) -> Any:
        app = self._get_app()
        return app.window(handle=self.main_hwnd)

    def send_to_me(self, files: list[Path], title: str, desc: str) -> None:
        app = self._get_app()
        main_win = self._get_main_window()
        # Find ribbon "내게 보내기"
        ribbon = None
        for c in main_win.descendants():
            if c.element_info.automation_id == "ribbonControl":
                ribbon = c
                break

        send_btn = None
        search_scope = ribbon.descendants() if ribbon else main_win.descendants()
        for ch in search_scope:
            c_name = ch.element_info.name or ""
            c_txt = ch.window_text() or ""
            if "내게" in c_name or "내게" in c_txt:
                send_btn = ch
                break

        if not send_btn:
            raise Es0Error("E_UI_NOT_FOUND", "Could not find '내게 보내기' button in ribbon")

        target_hwnd = ribbon.handle if ribbon else main_win.handle
        click_uia_screentoclient(target_hwnd, send_btn)

        # Wait for send popup
        popup_hwnd = 0
        deadline = time.time() + self.profile.ui_timeout_sec
        while time.time() < deadline:
            for w in app.windows():
                autoid = getattr(w.element_info, "automation_id", "") or ""
                txt = w.window_text() or ""
                if autoid == self.profile.send_popup_auto_id or (
                    "보내기" in txt and autoid != self.profile.main_auto_id
                ):
                    popup_hwnd = w.handle
                    break
            if popup_hwnd:
                break
            time.sleep(0.5)

        if not popup_hwnd:
            raise Es0Error("E_UI_TIMEOUT", "Send popup (FrmPackFilePop) did not appear")

        popup = app.window(handle=popup_hwnd)

        title_ctrl = find_child(popup, auto_id="txtTitle")
        text_ctrl = find_child(popup, auto_id="txtText")
        file_btn = find_child(popup, auto_id="btnFileOpenDialog")

        if not title_ctrl or not text_ctrl or not file_btn:
            raise Es0Error("E_UI_NOT_FOUND", "Could not find input controls in send popup")

        # Inject title
        set_devexpress_text(title_ctrl.handle, title)

        # Inject description
        set_devexpress_text(text_ctrl.handle, desc)

        # Click file open dialog button
        post_click_hwnd(file_btn.handle)

        # Wait for Win32 OpenFileDialog (#32770)
        file_dialog_hwnd: int | None = None
        dlg_deadline = time.time() + 10
        while time.time() < dlg_deadline:
            wins: list[int] = []

            def enum_dlg(h: int, _: Any, res: list[int] = wins) -> bool:
                if win32gui.IsWindowVisible(h):
                    cls = win32gui.GetClassName(h) or ""
                    txt = win32gui.GetWindowText(h) or ""
                    if cls == "#32770" or "열기" in txt or "Open" in txt:
                        res.append(h)
                return True

            win32gui.EnumWindows(enum_dlg, None)
            if wins:
                file_dialog_hwnd = wins[0]
                break
            time.sleep(0.3)

        if not file_dialog_hwnd:
            raise Es0Error("E_UI_TIMEOUT", "Open file dialog (#32770) did not appear")

        open_children: list[int] = []

        def enum_open_c(ch: int, _: Any) -> bool:
            open_children.append(ch)
            return True

        win32gui.EnumChildWindows(file_dialog_hwnd, enum_open_c, None)

        file_edit_hwnd = None
        open_btn_hwnd = None
        for ch in open_children:
            cls = (win32gui.GetClassName(ch) or "").upper()
            cid = win32gui.GetDlgCtrlID(ch)
            txt = win32gui.GetWindowText(ch) or ""
            if cid == 1148 and "EDIT" in cls:
                file_edit_hwnd = ch
            elif (cid == 1 or "열기" in txt or "&O" in txt) and "BUTTON" in cls:
                open_btn_hwnd = ch

        # Inject file paths into edit box
        paths_str = " ".join(f'"{p.resolve()}"' for p in files)
        if file_edit_hwnd:
            win32gui.SendMessage(file_edit_hwnd, win32con.WM_SETTEXT, 0, paths_str)  # type: ignore[arg-type]
            time.sleep(0.5)
            if open_btn_hwnd:
                win32gui.PostMessage(open_btn_hwnd, win32con.BM_CLICK, 0, 0)
                post_click_hwnd(open_btn_hwnd)
            else:
                win32gui.PostMessage(file_dialog_hwnd, win32con.WM_COMMAND, 1, 0)
        else:
            raise Es0Error("E_UI_NOT_FOUND", "Edit control in Open file dialog not found")

        time.sleep(2.0)

        # Check attached file count in gridAttachFile or lbFileCount
        count_confirmed = False
        detected_count = 0
        grid_deadline = time.time() + 8
        while time.time() < grid_deadline:
            # Method 1: Check lbFileCount label (e.g., '1 개')
            lb_file_count = find_child(popup, auto_id="lbFileCount")
            if lb_file_count:
                txt = (
                    lb_file_count.window_text()
                    or getattr(lb_file_count.element_info, "name", "")
                    or ""
                )
                m = re.search(r"(\d+)", txt)
                if m:
                    detected_count = int(m.group(1))
                    if detected_count == len(files):
                        count_confirmed = True
                        break

            # Method 2: Group rows in gridAttachFile by rectangle top
            grid = find_child(popup, auto_id="gridAttachFile")
            if grid:
                try:
                    raw_items = [
                        c
                        for c in grid.descendants()
                        if c.element_info.control_type in ("DataItem", "Custom")
                        and "header" not in (c.element_info.name or "").lower()
                    ]
                    seen_tops: set[int] = set()
                    for r in raw_items:
                        rect = r.rectangle()
                        if rect.height() > 0 and rect.width() > 0:
                            seen_tops.add(rect.top)
                    if len(seen_tops) == len(files):
                        detected_count = len(seen_tops)
                        count_confirmed = True
                        break
                except Exception:
                    pass

            time.sleep(0.5)

        if not count_confirmed:
            raise Es0Error(
                "E_ATTACH_MISMATCH",
                f"Attached file count mismatch: expected {len(files)}, got {detected_count}",
            )

        # Send button
        send_exec_btn = find_child(popup, auto_id="btnSend")
        if not send_exec_btn:
            raise Es0Error("E_UI_NOT_FOUND", "Could not find send button (btnSend) in send popup")
        post_click_hwnd(send_exec_btn.handle)

        # Handle confirmation dialogs
        for _ in range(5):
            time.sleep(1)
            popups = handle_modal_popups(app.process)
            if any("차단" in p or "정책" in p or "오류" in p or "실패" in p for p in popups):
                raise Es0Error(
                    "E_LEGACY_REJECTED",
                    f"FTC rejected transfer: {popups}",
                    hint="Check file transfer security policy",
                    details={"popup_text": " ".join(popups)},
                )

        # Wait for FrmPackFilePop to close
        close_deadline = time.time() + self.profile.ui_timeout_sec
        while time.time() < close_deadline:
            if not win32gui.IsWindow(popup_hwnd) or not win32gui.IsWindowVisible(popup_hwnd):
                break
            # Continue confirming any completion dialog
            handle_modal_popups(app.process)
            time.sleep(0.5)

    def send_clipboard(self) -> None:
        app = self._get_app()
        main_win = self._get_main_window()
        ribbon = None
        for c in main_win.descendants():
            if c.element_info.automation_id == "ribbonControl":
                ribbon = c
                break

        clip_btn = None
        search_scope = ribbon.descendants() if ribbon else main_win.descendants()
        for ch in search_scope:
            c_name = ch.element_info.name or ""
            c_txt = ch.window_text() or ""
            full = f"{c_name} {c_txt}"
            if "클립보드" in full and "보내기" in full:
                clip_btn = ch
                break

        if not clip_btn:
            raise Es0Error("E_UI_NOT_FOUND", "Could not find '클립보드 보내기' button in ribbon")

        target_hwnd = ribbon.handle if ribbon else main_win.handle
        click_uia_screentoclient(target_hwnd, clip_btn)
        time.sleep(1.5)
        handle_modal_popups(app.process)

    def _switch_nav_menu(self, menu_name: str) -> None:
        app = self._get_app()
        handle_modal_popups(app.process)
        main_win = self._get_main_window()
        nbc = None
        for c in main_win.descendants():
            if c.element_info.automation_id == "nbcLeftMenu":
                nbc = c
                break

        target_kw = (
            "받은" if "받은" in menu_name else ("보낸" if "보낸" in menu_name else menu_name)
        )
        search_scope = nbc.descendants() if nbc else main_win.descendants()
        nav_item = None
        for ch in search_scope:
            c_name = ch.element_info.name or ""
            c_txt = ch.window_text() or ""
            if target_kw in c_name or target_kw in c_txt:
                nav_item = ch
                break

        if nav_item and nbc:
            click_uia_screentoclient(nbc.handle, nav_item)
            time.sleep(1.5)

        # Click refresh button
        btn_refresh = None
        for ch in main_win.descendants():
            if ch.element_info.automation_id == "btnRefresh":
                btn_refresh = ch
                break
        if btn_refresh:
            post_click_hwnd(btn_refresh.handle)
            time.sleep(2.0)

    def list_inbox(self, limit: int = 20) -> list[InboxPost]:
        self._switch_nav_menu(self.profile.nav_inbox)
        main_win = self._get_main_window()
        grid = main_win.child_window(auto_id="packListGridControl")
        if not grid.exists(timeout=self.profile.ui_timeout_sec):
            raise Es0Error(
                "E_UI_TIMEOUT",
                f"받은 파일함 그리드를 {self.profile.ui_timeout_sec}초 내에 찾지 못함",
                details={"screen": "main", "selector": "packListGridControl"},
            )

        rows: list[Any] = []
        deadline = time.time() + self.profile.ui_timeout_sec
        while time.time() < deadline:
            try:
                # 1. Match Row N containers
                row_candidates = [
                    c
                    for c in grid.descendants()
                    if c.element_info.control_type in ("DataItem", "Custom")
                    and re.match(r"^Row\s+\d+$", c.element_info.name or "", re.IGNORECASE)
                ]
                if row_candidates:
                    rows = sorted(row_candidates, key=lambda x: x.rectangle().top)
                    break

                # 2. Fallback to unique Y-coordinate grouping
                raw_items = [
                    c
                    for c in grid.descendants()
                    if c.element_info.control_type in ("DataItem", "Custom")
                    and (
                        "row" in (c.element_info.name or "").lower()
                        or c.element_info.control_type == "DataItem"
                    )
                ]
                seen_tops: set[int] = set()
                rows = []
                for r in raw_items:
                    top = r.rectangle().top
                    if top not in seen_tops:
                        seen_tops.add(top)
                        rows.append(r)
                if rows:
                    rows = sorted(rows, key=lambda x: x.rectangle().top)
                    break
            except Exception:
                pass
            time.sleep(0.5)

        posts: list[InboxPost] = []
        seen_titles: set[str] = set()

        for row in rows[:limit]:
            try:
                row_text = row.window_text()
                # Click row to load attachments in bottom panel UcPackFileInfo
                click_uia_screentoclient(grid.handle, row)
                time.sleep(1.0)

                title = ""
                sender = "(untrusted)"
                sent_at = ""

                try:
                    lbl_t = main_win.child_window(auto_id="labelTitle")
                    if lbl_t.exists(timeout=0.3):
                        title = lbl_t.window_text() or lbl_t.element_info.name or ""
                except Exception:
                    pass

                try:
                    lbl_d = main_win.child_window(auto_id="labelSendDate")
                    if lbl_d.exists(timeout=0.3):
                        sent_at = lbl_d.window_text() or lbl_d.element_info.name or ""
                except Exception:
                    pass

                try:
                    lbl_s = main_win.child_window(auto_id="labelSendName")
                    if lbl_s.exists(timeout=0.3):
                        sender = lbl_s.window_text() or lbl_s.element_info.name or "(untrusted)"
                except Exception:
                    pass

                if not title or not sent_at:
                    cells = row.descendants(control_type="Custom") or row.descendants(
                        control_type="Text"
                    )
                    cell_texts = [c.window_text().strip() for c in cells if c.window_text().strip()]
                    for t in cell_texts:
                        if re.match(r"^\d{4}-\d{2}-\d{2}", t) and not sent_at:
                            sent_at = t
                        elif len(t) > 3 and not re.match(r"^\d+$", t) and not title:
                            title = t

                if not title:
                    title = row_text or "제목 없음"
                if not sent_at:
                    sent_at = time.strftime("%Y-%m-%d %H:%M:%S")

                if title in seen_titles:
                    continue
                seen_titles.add(title)

                # Read attachments from gridAttachFileList
                attachments = self._read_attachments(main_win)
                post_id = compute_post_id(title, sent_at, sender)

                posts.append(
                    InboxPost(
                        post_id=post_id,
                        title=title,
                        sender=sender,
                        sent_at=sent_at,
                        attachments=attachments,
                    )
                )
            except Exception:
                continue

        return posts

    def _read_attachments(self, main_win: Any) -> list[Attachment]:
        attachments: list[Attachment] = []
        try:
            detail_grid = main_win.child_window(auto_id="gridAttachFileList")
            raw_items = [
                c
                for c in detail_grid.descendants()
                if c.element_info.control_type in ("DataItem", "Custom")
                and (
                    "row" in (c.element_info.name or "").lower()
                    or c.element_info.control_type == "DataItem"
                )
            ]
            seen_tops: set[int] = set()
            att_rows = []
            for r in raw_items:
                top = r.rectangle().top
                if top not in seen_tops:
                    seen_tops.add(top)
                    att_rows.append(r)

            for r in att_rows:
                file_name = ""
                size_text = ""
                limit_num = 3
                count_num = 0

                cells = r.descendants()
                for c in cells:
                    c_name = c.element_info.name or ""
                    val = ""
                    try:
                        val = c.legacy_properties().get("Value", "") or c.window_text() or c_name
                    except Exception:
                        val = c.window_text() or c_name
                    val = val.strip()

                    if "파일명" in c_name:
                        file_name = val or file_name
                    elif "다운로드" in c_name and "횟수" in c_name and "제한" not in c_name:
                        nums = re.findall(r"\d+", val)
                        if nums:
                            count_num = int(nums[0])
                    elif "제한" in c_name:
                        nums = re.findall(r"\d+", val)
                        if nums:
                            limit_num = int(nums[0])
                    elif "크기" in c_name:
                        size_text = val or size_text
                    elif "." in val and not file_name:
                        file_name = val
                    elif any(unit in val for unit in ["B", "KB", "MB", "GB"]) and not size_text:
                        size_text = val

                if file_name:
                    attachments.append(
                        Attachment(
                            name=file_name,
                            size_text=size_text,
                            download_count=count_num,
                            download_limit=limit_num,
                        )
                    )
        except Exception:
            pass
        return attachments

    def download(self, post: InboxPost, attachment: Attachment) -> None:
        app = self._get_app()
        main_win = self._get_main_window()
        grid = main_win.child_window(auto_id="packListGridControl")

        # Select matching post row in packListGridControl
        row_candidates = [
            r
            for r in grid.descendants()
            if r.element_info.control_type in ("DataItem", "Custom")
            and re.match(r"^Row\s+\d+$", r.element_info.name or "", re.IGNORECASE)
        ]
        row_candidates = sorted(row_candidates, key=lambda x: x.rectangle().top)

        target_row = None
        for r in row_candidates:
            for ch in r.descendants():
                try:
                    val = (
                        ch.legacy_properties().get("Value", "")
                        or ch.window_text()
                        or ch.element_info.name
                        or ""
                    ).strip()
                except Exception:
                    val = (ch.window_text() or ch.element_info.name or "").strip()
                if val and (
                    post.title.strip() in val or (len(val) >= 5 and val in post.title.strip())
                ):
                    target_row = r
                    break
            if target_row:
                break

        if not target_row:
            for r in grid.descendants():
                txt = (r.window_text() or r.element_info.name or "").strip()
                if txt and (post.title.strip() in txt or txt in post.title.strip()):
                    target_row = r
                    break

        if target_row:
            click_uia_screentoclient(grid.handle, target_row)
            time.sleep(1.5)

        detail_grid = main_win.child_window(auto_id="gridAttachFileList")
        dl_btn = None

        # Group all cells in detail_grid by vertical top coordinate
        cells_by_top: dict[int, list[Any]] = {}
        for c in detail_grid.descendants():
            if c.element_info.control_type in ("DataItem", "Custom"):
                try:
                    rect = c.rectangle()
                    if rect.height() > 0 and rect.width() > 0:
                        top_key = None
                        for k in cells_by_top:
                            if abs(k - rect.top) <= 4:
                                top_key = k
                                break
                        if top_key is None:
                            top_key = rect.top
                            cells_by_top[top_key] = []
                        cells_by_top[top_key].append(c)
                except Exception:
                    pass

        # Find row matching attachment name
        matched_cells: list[Any] | None = None
        for top_k in sorted(cells_by_top.keys()):
            row_cells = cells_by_top[top_k]
            row_texts: list[str] = []
            for c in row_cells:
                try:
                    v = (
                        c.legacy_properties().get("Value", "")
                        or c.window_text()
                        or c.element_info.name
                        or ""
                    )
                except Exception:
                    v = c.window_text() or c.element_info.name or ""
                row_texts.append(v.strip())

            if any(attachment.name in t for t in row_texts if t):
                matched_cells = row_cells
                break

        if matched_cells:
            for c in matched_cells:
                c_name = c.element_info.name or ""
                if "다운로드" in c_name and "제한" not in c_name and "횟수" not in c_name:
                    dl_btn = c
                    break

        # Fallback to any download cell in detail_grid
        if not dl_btn:
            for c in detail_grid.descendants():
                c_name = c.element_info.name or ""
                if "다운로드" in c_name and "제한" not in c_name and "횟수" not in c_name:
                    dl_btn = c
                    break

        if dl_btn:
            # First click focuses row / in-place button editor
            click_uia_screentoclient(detail_grid.handle, dl_btn)
            time.sleep(0.3)
            # Second click triggers download button
            click_uia_screentoclient(detail_grid.handle, dl_btn)
        else:
            btn_all_dl = find_child(main_win, auto_id="btnAllDownload")
            if btn_all_dl:
                post_click_hwnd(btn_all_dl.handle)
            else:
                raise Es0Error(
                    "E_UI_NOT_FOUND", f"Download button for '{attachment.name}' not found"
                )

        time.sleep(1.5)
        # Handle completion popups with retries
        deadline = time.time() + 8
        while time.time() < deadline:
            popups = handle_modal_popups(app.process, allowed_buttons=["확인", "예", "OK", "닫기"])
            if popups:
                break
            time.sleep(0.5)

    def list_sent(self, limit: int = 20) -> list[SentPost]:
        self._switch_nav_menu(self.profile.nav_sent)
        main_win = self._get_main_window()
        grid = main_win.child_window(auto_id="packListGridControl")
        if not grid.exists(timeout=self.profile.ui_timeout_sec):
            raise Es0Error(
                "E_UI_TIMEOUT",
                f"보낸 파일함 그리드를 {self.profile.ui_timeout_sec}초 내에 찾지 못함",
                details={"screen": "main", "selector": "packListGridControl"},
            )

        rows: list[Any] = []
        deadline = time.time() + self.profile.ui_timeout_sec
        while time.time() < deadline:
            try:
                # 1. Match Row N containers
                row_candidates = [
                    c
                    for c in grid.descendants()
                    if c.element_info.control_type in ("DataItem", "Custom")
                    and re.match(r"^Row\s+\d+$", c.element_info.name or "", re.IGNORECASE)
                ]
                if row_candidates:
                    rows = sorted(row_candidates, key=lambda x: x.rectangle().top)
                    break

                # 2. Fallback to unique Y-coordinate grouping
                raw_items = [
                    c
                    for c in grid.descendants()
                    if c.element_info.control_type in ("DataItem", "Custom")
                    and (
                        "row" in (c.element_info.name or "").lower()
                        or c.element_info.control_type == "DataItem"
                    )
                ]
                seen_tops: set[int] = set()
                rows = []
                for r in raw_items:
                    top = r.rectangle().top
                    if top not in seen_tops:
                        seen_tops.add(top)
                        rows.append(r)
                if rows:
                    rows = sorted(rows, key=lambda x: x.rectangle().top)
                    break
            except Exception:
                pass
            time.sleep(0.5)

        sent_posts: list[SentPost] = []
        for row in rows[:limit]:
            try:
                title = ""
                sent_at = ""
                approval_raw = ""
                file_count = 1

                for c in row.descendants():
                    c_name = c.element_info.name or ""
                    try:
                        v = (
                            c.legacy_properties().get("Value", "")
                            or c.window_text()
                            or c.element_info.name
                            or ""
                        ).strip()
                    except Exception:
                        v = (c.window_text() or c.element_info.name or "").strip()

                    if not v or v in ("Unchecked", "Checked", "선택", "첨부"):
                        continue

                    # Strip DevExpress HTML formatting like <color='blue'>...</color>
                    clean_v = re.sub(r"<[^>]+>", "", v).strip()

                    if "제목" in c_name:
                        title = clean_v
                    elif "상태" in c_name or "결재" in c_name:
                        approval_raw = clean_v
                    elif "날짜" in c_name or "일시" in c_name:
                        sent_at = clean_v
                    elif "개수" in c_name:
                        nums = re.findall(r"\d+", clean_v)
                        if nums:
                            file_count = int(nums[0])
                    else:
                        # Fallback parsing
                        if re.match(r"^\d{2,4}-\d{2}-\d{2}", clean_v) and not sent_at:
                            sent_at = clean_v
                        elif (
                            any(
                                kw in clean_v
                                for kw in ["결재", "승인", "반려", "기안", "진행", "완료", "예외"]
                            )
                            and not approval_raw
                        ):
                            approval_raw = clean_v
                        elif len(clean_v) > 3 and not re.match(r"^\d+$", clean_v) and not title:
                            title = clean_v

                # Normalize 2-digit year "26-10-13" -> "2026-10-13"
                if sent_at and re.match(r"^\d{2}-\d{2}-\d{2}", sent_at):
                    sent_at = "20" + sent_at

                if not approval_raw:
                    approval_raw = "결재 예외"
                if not title:
                    title = row.window_text() or "제목 없음"
                if not sent_at:
                    sent_at = time.strftime("%Y-%m-%d %H:%M:%S")

                status, cleaned_approval = map_approval_status(approval_raw)
                post_id = compute_post_id(title, sent_at)

                sent_posts.append(
                    SentPost(
                        post_id=post_id,
                        title=title,
                        sent_at=sent_at,
                        approval_state=cleaned_approval,
                        status=status,
                        file_count=file_count,
                    )
                )
            except Exception:
                continue

        return sent_posts

    def get_settings(self) -> FtcSettings:
        app = self._get_app()
        main_win = self._get_main_window()
        ribbon = None
        for c in main_win.descendants():
            if c.element_info.automation_id == "ribbonControl":
                ribbon = c
                break

        info_btn = None
        search_scope = ribbon.descendants() if ribbon else main_win.descendants()
        for ch in search_scope:
            c_name = ch.element_info.name or ""
            c_txt = ch.window_text() or ""
            full = f"{c_name} {c_txt}"
            if "정보" in full and "변경" in full:
                info_btn = ch
                break

        if not info_btn:
            raise Es0Error("E_UI_NOT_FOUND", "Could not find '정보 변경' button in ribbon")

        target_hwnd = ribbon.handle if ribbon else main_win.handle
        click_uia_screentoclient(target_hwnd, info_btn)

        popup_hwnd = 0
        deadline = time.time() + self.profile.ui_timeout_sec
        while time.time() < deadline:

            def enum_w(h: int, _: Any) -> bool:
                nonlocal popup_hwnd
                if win32gui.IsWindow(h) and win32gui.IsWindowVisible(h):
                    _, w_pid = win32process.GetWindowThreadProcessId(h)
                    if w_pid == app.process:
                        txt = win32gui.GetWindowText(h)
                        if "정보 변경" in txt and h != main_win.handle:
                            popup_hwnd = h
                            return False
                return True

            try:
                win32gui.EnumWindows(enum_w, None)
            except Exception:
                pass
            if popup_hwnd:
                break
            time.sleep(0.5)

        download_dir = Path.home() / "Downloads"
        session_timeout = 999

        if not popup_hwnd:
            return FtcSettings(
                download_dir=download_dir,
                session_timeout_min=session_timeout,
            )

        popup = app.window(handle=popup_hwnd)

        try:
            tab_container = find_child(popup, auto_id="tabCtrlModify")
            tab_hwnd = tab_container.handle if tab_container else popup_hwnd

            # Read session timeout
            try:
                session_tab = find_child(popup, name="세션")
                if session_tab:
                    click_uia_screentoclient(tab_hwnd, session_tab)
                    time.sleep(0.5)
                timeout_edit = find_child(popup, auto_id="txtSessionTimeout")
                if timeout_edit:
                    val_text = timeout_edit.window_text()
                    if val_text.isdigit():
                        session_timeout = int(val_text)
            except Exception:
                pass

            # Read download path
            try:
                path_tab = find_child(popup, name="경로")
                if path_tab:
                    click_uia_screentoclient(tab_hwnd, path_tab)
                    time.sleep(0.5)
                path_edit = find_child(popup, auto_id="file_download_path")
                if path_edit:
                    val_path = ""
                    try:
                        val_path = (
                            path_edit.legacy_properties().get("Value", "")
                            or path_edit.window_text()
                            or path_edit.element_info.name
                        )
                    except Exception:
                        val_path = path_edit.window_text()
                    if val_path:
                        download_dir = Path(val_path)
            except Exception:
                pass
        finally:
            # Close dialog without saving
            try:
                cancel_btn = find_child(popup, auto_id="cancel")
                if cancel_btn:
                    post_click_hwnd(cancel_btn.handle)
                else:
                    win32gui.PostMessage(popup_hwnd, win32con.WM_CLOSE, 0, 0)
            except Exception:
                win32gui.PostMessage(popup_hwnd, win32con.WM_CLOSE, 0, 0)

            # Wait for popup to actually close
            close_deadline = time.time() + 3.0
            while time.time() < close_deadline and win32gui.IsWindow(popup_hwnd):
                time.sleep(0.1)

        return FtcSettings(
            download_dir=download_dir,
            session_timeout_min=session_timeout,
        )

    def set_settings(self, download_dir: Path | None, session_timeout: int | None) -> FtcSettings:
        app = self._get_app()
        main_win = self._get_main_window()
        ribbon = None
        for c in main_win.descendants():
            if c.element_info.automation_id == "ribbonControl":
                ribbon = c
                break

        info_btn = None
        search_scope = ribbon.descendants() if ribbon else main_win.descendants()
        for ch in search_scope:
            c_name = ch.element_info.name or ""
            c_txt = ch.window_text() or ""
            full = f"{c_name} {c_txt}"
            if "정보" in full and "변경" in full:
                info_btn = ch
                break

        if not info_btn:
            raise Es0Error("E_UI_NOT_FOUND", "Could not find '정보 변경' button in ribbon")

        target_hwnd = ribbon.handle if ribbon else main_win.handle
        click_uia_screentoclient(target_hwnd, info_btn)

        popup_hwnd = 0
        deadline = time.time() + self.profile.ui_timeout_sec
        while time.time() < deadline:

            def enum_w_set(h: int, _: Any) -> bool:
                nonlocal popup_hwnd
                if win32gui.IsWindow(h) and win32gui.IsWindowVisible(h):
                    _, w_pid = win32process.GetWindowThreadProcessId(h)
                    if w_pid == app.process:
                        txt = win32gui.GetWindowText(h)
                        if "정보 변경" in txt and h != main_win.handle:
                            popup_hwnd = h
                            return False
                return True

            try:
                win32gui.EnumWindows(enum_w_set, None)
            except Exception:
                pass
            if popup_hwnd:
                break
            time.sleep(0.5)

        if not popup_hwnd:
            raise Es0Error("E_UI_TIMEOUT", "Settings popup (FrmModify) did not appear")

        popup = app.window(handle=popup_hwnd)
        tab_container = find_child(popup, auto_id="tabCtrlModify")
        tab_hwnd = tab_container.handle if tab_container else popup_hwnd

        if session_timeout is not None:
            try:
                session_tab = find_child(popup, name="세션")
                if session_tab:
                    click_uia_screentoclient(tab_hwnd, session_tab)
                    time.sleep(0.5)
                timeout_edit = find_child(popup, auto_id="txtSessionTimeout")
                if timeout_edit:
                    set_devexpress_text(timeout_edit.handle, str(session_timeout))
            except Exception as e:
                raise Es0Error("E_UI_NOT_FOUND", f"Failed to modify session timeout: {e}") from e

        if download_dir is not None:
            try:
                path_tab = find_child(popup, name="경로")
                if path_tab:
                    click_uia_screentoclient(tab_hwnd, path_tab)
                    time.sleep(0.5)
                path_edit = find_child(popup, auto_id="file_download_path")
                if path_edit:
                    set_devexpress_text(path_edit.handle, str(download_dir))
            except Exception as e:
                raise Es0Error("E_UI_NOT_FOUND", f"Failed to modify download path: {e}") from e

        # Click save button
        save_btn = find_child(popup, auto_id="save")
        if save_btn:
            post_click_hwnd(save_btn.handle)
        time.sleep(1)
        handle_modal_popups(app.process)

        # Close if still open
        if win32gui.IsWindow(popup_hwnd):
            cancel_btn = find_child(popup, auto_id="cancel")
            if cancel_btn:
                post_click_hwnd(cancel_btn.handle)
            else:
                win32gui.PostMessage(popup_hwnd, win32con.WM_CLOSE, 0, 0)

        close_deadline = time.time() + 3.0
        while time.time() < close_deadline and win32gui.IsWindow(popup_hwnd):
            time.sleep(0.1)

        return self.get_settings()

    def dump_ui(self) -> dict[str, Any]:
        main_win = self._get_main_window()
        tree: dict[str, Any] = {
            "title": main_win.window_text(),
            "handle": main_win.handle,
            "children": [],
        }

        try:
            for ch in main_win.children():
                tree["children"].append(
                    {
                        "auto_id": getattr(ch.element_info, "automation_id", ""),
                        "title": ch.window_text(),
                        "control_type": getattr(ch.element_info, "control_type", ""),
                        "class_name": ch.class_name(),
                    }
                )
        except Exception as e:
            tree["error"] = str(e)

        return tree
