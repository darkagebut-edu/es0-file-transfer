"""Pywinauto UIA driver implementation for FTC client."""

from __future__ import annotations

import json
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
from es0_file_transfer.adapters.uia.session import ensure_ftc_session, find_ftc_processes
from es0_file_transfer.adapters.uia.win32 import (
    cleanup_ftc_windows,
    click_uia_screentoclient,
    handle_modal_popups,
    has_visible_popup_windows,
    post_click_hwnd,
    set_devexpress_text,
)
from es0_file_transfer.core.approval import map_approval_status
from es0_file_transfer.core.errors import Es0Error
from es0_file_transfer.core.ids import compute_post_id
from es0_file_transfer.core.validate import parse_iso_time
from es0_file_transfer.infra.config import AppConfig
from es0_file_transfer.infra.paths import get_app_data_root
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


def _get_cell_value(cell: Any) -> str:
    """Read value from a DevExpress grid cell reliably without returning raw 'col row N' names."""
    val = ""
    try:
        val = str(cell.legacy_properties().get("Value", "") or "")
    except Exception:
        pass
    if not val:
        try:
            val = str(cell.iface_value.CurrentValue or "")
        except Exception:
            pass
    if not val:
        try:
            wtxt = str(cell.window_text() or "")
            if wtxt and not re.search(r"\brow\s+\d+\s*$", wtxt, re.IGNORECASE):
                val = wtxt
        except Exception:
            pass
    if not val:
        try:
            cname = str(getattr(cell.element_info, "name", "") or "")
            if cname and not re.search(r"\brow\s+\d+\s*$", cname, re.IGNORECASE):
                val = cname
        except Exception:
            pass
    val = re.sub(r"<[^>]+>", "", val).strip()
    if re.search(r"\brow\s+\d+\s*$", val, re.IGNORECASE):
        return ""
    return val


class UiaFtcDriver:
    """Production driver interacting with FTC client via PyWinAuto UIA."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.profile: UiProfile = get_profile(config.ftc.profile)
        self.app: Application | None = None
        self.main_hwnd: int = 0
        self.session_info: SessionInfo | None = None
        self._selected_post_id: str | None = None
        self._post_row_index: dict[str, int] = {}
        self._cached_download_dir: Path | None = None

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
        if (
            self.main_hwnd
            and win32gui.IsWindow(self.main_hwnd)
            and win32gui.IsIconic(self.main_hwnd)
        ):
            win32gui.ShowWindow(self.main_hwnd, win32con.SW_SHOWNOACTIVATE)
            time.sleep(0.08)
        return self.app

    def _get_main_window(self) -> Any:
        app = self._get_app()
        return app.window(handle=self.main_hwnd)

    def _get_cache_file(self) -> Path:
        return get_app_data_root() / "settings_cache.json"

    def _save_cached_download_dir(self, download_dir: Path) -> None:
        self._cached_download_dir = download_dir
        try:
            cache_file = self._get_cache_file()
            cache_file.parent.mkdir(parents=True, exist_ok=True)
            cache_file.write_text(
                json.dumps({"download_dir": str(download_dir)}, ensure_ascii=False),
                encoding="utf-8",
            )
        except Exception:
            pass

    def get_download_dir(self) -> Path:
        """Resolve FTC download directory without opening FrmModify UI popup."""
        if self.config.receive.download_dir is not None:
            return self.config.receive.download_dir
        if self._cached_download_dir is not None:
            return self._cached_download_dir
        try:
            cache_file = self._get_cache_file()
            if cache_file.exists():
                data = json.loads(cache_file.read_text(encoding="utf-8"))
                dl_str = data.get("download_dir")
                if dl_str:
                    p = Path(dl_str)
                    if p.exists() or p.parent.exists():
                        self._cached_download_dir = p
                        return p
        except Exception:
            pass
        return Path.home() / "Downloads"

    def dismiss_popups(self, duration_sec: float = 0.6) -> list[str]:
        """Poll and dismiss any modal or completion popups belonging to FTC."""
        pid = self.app.process if (self.app and getattr(self.app, "process", None)) else 0
        if not pid:
            pids = find_ftc_processes(self.config.ftc.program_path.name, self.profile)
            pid = pids[0] if pids else 0
        if not pid:
            return []

        exclude = {self.main_hwnd} if self.main_hwnd else set()
        collected: list[str] = []
        start_time = time.time()
        deadline = start_time + max(duration_sec, 0.15)
        max_deadline = start_time + max(duration_sec, 5.0)
        while time.time() < deadline:
            popups = handle_modal_popups(
                pid,
                allowed_buttons=["확인", "예", "OK", "닫기", "덮어쓰기", "저장", "Yes", "Close"],
                exclude_hwnds=exclude,
                profile=self.profile,
            )
            if popups:
                collected.extend(popups)
                deadline = max(deadline, time.time() + 0.3)

            has_active = has_visible_popup_windows(pid, exclude_hwnds=exclude, profile=self.profile)
            main_disabled = False
            if self.main_hwnd and win32gui.IsWindow(self.main_hwnd):
                try:
                    if hasattr(win32gui, "IsWindowEnabled"):
                        main_disabled = not bool(win32gui.IsWindowEnabled(self.main_hwnd))
                except Exception:
                    main_disabled = False

            if (has_active or main_disabled) and time.time() + 0.15 >= deadline:
                deadline = min(max_deadline, time.time() + 0.35)
            elif collected and not has_active and not main_disabled:
                break

            time.sleep(0.12)
        return collected

    def cleanup(self) -> None:
        """Close all remaining alert/popup windows and minimize FTC main window."""
        pid = self.app.process if (self.app and getattr(self.app, "process", None)) else 0
        if not pid:
            pids = find_ftc_processes(self.config.ftc.program_path.name, self.profile)
            pid = pids[0] if pids else 0
        if pid:
            cleanup_ftc_windows(
                pid, self.main_hwnd, self.config.behavior.window_mode, profile=self.profile
            )

    def send_to_me(self, files: list[Path], title: str, desc: str) -> None:
        app = self._get_app()
        main_win = self._get_main_window()
        # Find ribbon "내게 보내기"
        ribbon = None
        for c in main_win.descendants():
            if c.element_info.automation_id == self.profile.ribbon_auto_id:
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

        # Wait for send popup with fast polling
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
            time.sleep(0.15)

        if not popup_hwnd:
            raise Es0Error("E_UI_TIMEOUT", "Send popup (FrmPackFilePop) did not appear")

        popup = app.window(handle=popup_hwnd)

        # Ensure target network checkbox (chkNetwork_01) is checked if present
        if self.profile.target_network_checkbox:
            net_chk = find_child(popup, auto_id=self.profile.target_network_checkbox)
            if net_chk is not None:
                try:
                    t_state = getattr(net_chk.iface_toggle, "CurrentToggleState", 1)
                    if t_state == 0:
                        post_click_hwnd(net_chk.handle)
                except Exception:
                    pass

        title_ctrl = find_child(popup, auto_id=self.profile.send_title_input_auto_id)
        text_ctrl = find_child(popup, auto_id=self.profile.send_desc_input_auto_id)
        file_btn = find_child(popup, auto_id=self.profile.send_file_open_btn_auto_id)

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
        dlg_deadline = time.time() + 15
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
            time.sleep(0.1)

        if not file_dialog_hwnd:
            raise Es0Error("E_UI_TIMEOUT", "Open file dialog (#32770) did not appear")

        open_children: list[int] = []

        def enum_open_c(ch: int, _: Any) -> bool:
            open_children.append(ch)
            return True

        win32gui.EnumChildWindows(file_dialog_hwnd, enum_open_c, None)

        def find_deep_edit(hwnd: int) -> int | None:
            """Recursively find Edit control with cid=1148 inside nested ComboBoxEx32/ComboBox."""
            children: list[int] = []

            def enum_cb(ch: int, _: Any) -> bool:
                children.append(ch)
                return True

            try:
                win32gui.EnumChildWindows(hwnd, enum_cb, None)
            except Exception:
                return None
            for ch in children:
                cls = (win32gui.GetClassName(ch) or "").upper()
                cid = win32gui.GetDlgCtrlID(ch)
                if cid == 1148 and "EDIT" in cls:
                    return ch
                found = find_deep_edit(ch)
                if found:
                    return found
            return None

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

        # Fallback: deep search for Edit control (modern IFileDialog nests Edit inside ComboBoxEx32)
        if not file_edit_hwnd:
            file_edit_hwnd = find_deep_edit(file_dialog_hwnd)

        # Inject file paths into edit box
        paths_str = " ".join(f'"{p.resolve()}"' for p in files)
        if file_edit_hwnd:
            win32gui.SendMessage(file_edit_hwnd, win32con.WM_SETTEXT, 0, paths_str)  # type: ignore[arg-type]
            time.sleep(0.15)
            if open_btn_hwnd:
                win32gui.PostMessage(open_btn_hwnd, win32con.BM_CLICK, 0, 0)
                post_click_hwnd(open_btn_hwnd)
            else:
                win32gui.PostMessage(file_dialog_hwnd, win32con.WM_COMMAND, 1, 0)
        else:
            raise Es0Error("E_UI_NOT_FOUND", "Edit control in Open file dialog not found")

        # Wait for file dialog to close via fast polling instead of fixed sleep
        dlg_close_deadline = time.time() + 3.0
        while time.time() < dlg_close_deadline:
            if not win32gui.IsWindow(file_dialog_hwnd) or not win32gui.IsWindowVisible(
                file_dialog_hwnd
            ):
                break
            time.sleep(0.1)

        # Check attached file count in gridAttachFile or lbFileCount
        count_confirmed = False
        detected_count = 0
        grid_deadline = time.time() + 8
        while time.time() < grid_deadline:
            # Method 1: Check lbFileCount label (e.g., '1 개')
            lb_file_count = find_child(popup, auto_id=self.profile.send_file_count_label_auto_id)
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
            grid = find_child(popup, auto_id=self.profile.send_attachment_grid_auto_id)
            if grid:
                try:
                    raw_items = [
                        c
                        for c in grid.descendants()
                        if c.element_info.control_type in ("DataItem", "Custom")
                        and "header" not in (c.element_info.name or "").lower()
                        and "data panel" not in (c.element_info.name or "").lower()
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

            time.sleep(0.15)

        if not count_confirmed:
            raise Es0Error(
                "E_ATTACH_MISMATCH",
                f"Attached file count mismatch: expected {len(files)}, got {detected_count}",
            )

        # Send button
        send_exec_btn = find_child(popup, auto_id=self.profile.send_execute_btn_auto_id)
        if not send_exec_btn:
            raise Es0Error(
                "E_UI_NOT_FOUND",
                f"Could not find send button ({self.profile.send_execute_btn_auto_id}) in send popup",
            )
        post_click_hwnd(send_exec_btn.handle)

        # Fast-poll confirmation and completion dialogs and exit as soon as FrmPackFilePop closes
        close_deadline = time.time() + self.profile.ui_timeout_sec
        exclude_set = {self.main_hwnd, popup_hwnd} if self.main_hwnd else {popup_hwnd}
        while time.time() < close_deadline:
            popups = handle_modal_popups(
                app.process, exclude_hwnds=exclude_set, profile=self.profile
            )
            if any("차단" in p or "정책" in p or "오류" in p or "실패" in p for p in popups):
                raise Es0Error(
                    "E_LEGACY_REJECTED",
                    f"FTC rejected transfer: {popups}",
                    hint="Check file transfer security policy",
                    details={"popup_text": " ".join(popups)},
                )
            if not win32gui.IsWindow(popup_hwnd) or not win32gui.IsWindowVisible(popup_hwnd):
                break
            time.sleep(0.15)

        # Sweep any completion alert popup ("전송 완료" etc.) that appears right after send popup closes
        post_popups = self.dismiss_popups(duration_sec=0.8)
        if any("차단" in p or "정책" in p or "오류" in p or "실패" in p for p in post_popups):
            raise Es0Error(
                "E_LEGACY_REJECTED",
                f"FTC rejected transfer: {post_popups}",
                hint="Check file transfer security policy",
                details={"popup_text": " ".join(post_popups)},
            )

    def send_clipboard(self) -> None:
        app = self._get_app()
        main_win = self._get_main_window()
        ribbon = None
        for c in main_win.descendants():
            if c.element_info.automation_id == self.profile.ribbon_auto_id:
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
        time.sleep(0.4)
        self.dismiss_popups(duration_sec=1.0)
        handle_modal_popups(app.process, profile=self.profile)

    def _switch_nav_menu(self, menu_name: str) -> None:
        app = self._get_app()
        self._selected_post_id = None
        handle_modal_popups(
            app.process,
            exclude_hwnds={self.main_hwnd} if self.main_hwnd else None,
            profile=self.profile,
        )
        main_win = self._get_main_window()
        nbc = None
        for c in main_win.descendants():
            if c.element_info.automation_id == self.profile.nav_menu_auto_id:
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
            time.sleep(0.4)

        # Click refresh button
        btn_refresh = None
        for ch in main_win.descendants():
            if ch.element_info.automation_id == self.profile.refresh_btn_auto_id:
                btn_refresh = ch
                break
        if btn_refresh:
            post_click_hwnd(btn_refresh.handle)
            time.sleep(0.5)

    def _extract_post_row_summary(self, row: Any) -> tuple[str, str, str, int]:
        """Extract (title, sender, sent_at, file_count) directly from packListGridControl row cells."""
        title = ""
        sender = "(untrusted)"
        sent_at = ""
        file_count = 1

        try:
            for c in row.descendants():
                c_name = getattr(c.element_info, "name", "") or ""
                clean_v = _get_cell_value(c)
                if not clean_v or clean_v in ("Unchecked", "Checked", "선택", "상태", "첨부"):
                    continue

                if "제목" in c_name:
                    title = clean_v
                elif "보낸 사람" in c_name or "보낸사람" in c_name or "송신자" in c_name:
                    sender = clean_v
                elif "날짜" in c_name or "일자" in c_name or "일시" in c_name:
                    sent_at = clean_v
                elif "개수" in c_name or "첨부" in c_name:
                    nums = re.findall(r"\d+", clean_v)
                    if nums:
                        file_count = int(nums[0])
                else:
                    if re.match(r"^\d{2,4}-\d{2}-\d{2}", clean_v) and not sent_at:
                        sent_at = clean_v
                    elif (
                        len(clean_v) > 3
                        and not re.match(r"^\d+$", clean_v)
                        and not any(
                            kw in clean_v
                            for kw in ("결재", "승인", "반려", "기안", "진행", "완료", "예외")
                        )
                        and not title
                    ):
                        title = clean_v
        except Exception:
            pass

        if sent_at and re.match(r"^\d{2}-\d{2}-\d{2}", sent_at):
            sent_at = "20" + sent_at

        return title.strip(), sender.strip(), sent_at.strip(), file_count

    def list_inbox(self, limit: int = 20, filter_rule: Any | None = None) -> list[InboxPost]:
        self._switch_nav_menu(self.profile.nav_inbox)
        main_win = self._get_main_window()
        grid = main_win.child_window(auto_id=self.profile.inbox_grid_auto_id)
        if not grid.exists(timeout=self.profile.ui_timeout_sec):
            raise Es0Error(
                "E_UI_TIMEOUT",
                f"받은 파일함 그리드를 {self.profile.ui_timeout_sec}초 내에 찾지 못함",
                details={"screen": "main", "selector": self.profile.inbox_grid_auto_id},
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
                    and "data panel" not in (c.element_info.name or "").lower()
                    and "header" not in (c.element_info.name or "").lower()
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
            time.sleep(0.15)

        posts: list[InboxPost] = []
        seen_titles: set[str] = set()
        has_filters = bool(
            filter_rule is not None
            and hasattr(filter_rule, "has_any_filter")
            and filter_rule.has_any_filter()
        )
        consecutive_all_read = 0
        older_than_since_streak = 0
        prev_sent_at = ""
        prev_att_sig: tuple[tuple[str, int], ...] | None = None
        self._post_row_index.clear()

        for row_idx, row in enumerate(rows[:limit]):
            try:
                # Pre-read row summary from packListGridControl cells before clicking
                row_title, row_sender, row_sent_at, row_file_count = self._extract_post_row_summary(
                    row
                )

                dedup_key = f"{row_title}|{row_sent_at}" if row_sent_at else row_title
                if dedup_key and dedup_key in seen_titles:
                    continue

                # Pre-filter by title_contains and since/until BEFORE clicking the row
                if filter_rule is not None:
                    title_filter = getattr(filter_rule, "title_contains", None)
                    if title_filter and row_title and title_filter.lower() not in row_title.lower():
                        seen_titles.add(dedup_key)
                        eff_sent_at = row_sent_at or time.strftime("%Y-%m-%d %H:%M:%S")
                        post_id = compute_post_id(row_title, eff_sent_at, row_sender)
                        self._post_row_index[post_id] = row_idx
                        posts.append(
                            InboxPost(
                                post_id=post_id,
                                title=row_title,
                                sender=row_sender,
                                sent_at=eff_sent_at,
                                attachments=[
                                    Attachment(name=f"skipped_{i}", download_count=1)
                                    for i in range(max(row_file_count, 1))
                                ],
                            )
                        )
                        continue

                    since_dt = getattr(filter_rule, "since", None)
                    until_dt = getattr(filter_rule, "until", None)
                    if (since_dt or until_dt) and row_sent_at:
                        try:
                            post_dt = parse_iso_time(row_sent_at.replace(" ", "T"))
                        except Exception:
                            post_dt = None
                        if post_dt is not None and (
                            (since_dt and post_dt < since_dt) or (until_dt and post_dt > until_dt)
                        ):
                            eff_title = row_title or row.window_text() or "제목 없음"
                            eff_key = f"{eff_title}|{row_sent_at}"
                            seen_titles.add(eff_key)
                            post_id = compute_post_id(eff_title, row_sent_at, row_sender)
                            self._post_row_index[post_id] = row_idx
                            posts.append(
                                InboxPost(
                                    post_id=post_id,
                                    title=eff_title,
                                    sender=row_sender,
                                    sent_at=row_sent_at,
                                    attachments=[
                                        Attachment(name=f"skipped_{i}", download_count=1)
                                        for i in range(max(row_file_count, 1))
                                    ],
                                )
                            )
                            if since_dt and post_dt < since_dt:
                                older_than_since_streak += 1
                                if older_than_since_streak >= 2:
                                    break
                            continue

                # If no filters are active, stop clicking old history once we pass 3 consecutive already-read posts
                if not has_filters and consecutive_all_read >= 3:
                    break

                # Click row to load attachments in bottom panel UcPackFileInfo
                click_uia_screentoclient(grid.handle, row)
                time.sleep(0.15)

                title = row_title
                sender = row_sender
                sent_at = row_sent_at

                if not title:
                    lbl_t = find_child(main_win, auto_id=self.profile.title_label_auto_id)
                    if lbl_t:
                        title = (lbl_t.window_text() or lbl_t.element_info.name or "").strip()

                if not sent_at:
                    lbl_d = find_child(main_win, auto_id=self.profile.send_date_label_auto_id)
                    if lbl_d:
                        sent_at = (lbl_d.window_text() or lbl_d.element_info.name or "").strip()

                if sender == "(untrusted)":
                    lbl_s = find_child(main_win, auto_id=self.profile.sender_label_auto_id)
                    if lbl_s:
                        sender = (
                            lbl_s.window_text() or lbl_s.element_info.name or "(untrusted)"
                        ).strip()

                if not title:
                    title = (row.window_text() or "제목 없음").strip()
                if not sent_at:
                    sent_at = time.strftime("%Y-%m-%d %H:%M:%S")

                final_key = f"{title}|{sent_at}" if row_sent_at else title
                if final_key in seen_titles:
                    continue
                seen_titles.add(final_key)

                post_id = compute_post_id(title, sent_at, sender)
                self._selected_post_id = post_id
                self._post_row_index[post_id] = row_idx

                # Post-click time filter check (when row_sent_at wasn't available prior to clicking)
                if filter_rule is not None:
                    since_dt = getattr(filter_rule, "since", None)
                    until_dt = getattr(filter_rule, "until", None)
                    if (since_dt or until_dt) and sent_at:
                        try:
                            post_dt_clicked = parse_iso_time(sent_at.replace(" ", "T"))
                        except Exception:
                            post_dt_clicked = None
                        if post_dt_clicked is not None and (
                            (since_dt and post_dt_clicked < since_dt)
                            or (until_dt and post_dt_clicked > until_dt)
                        ):
                            posts.append(
                                InboxPost(
                                    post_id=post_id,
                                    title=title,
                                    sender=sender,
                                    sent_at=sent_at,
                                    attachments=[
                                        Attachment(name=f"skipped_{i}", download_count=1)
                                        for i in range(max(row_file_count, 1))
                                    ],
                                )
                            )
                            if since_dt and post_dt_clicked < since_dt:
                                older_than_since_streak += 1
                                if older_than_since_streak >= 1:
                                    break
                            continue

                older_than_since_streak = 0

                # Poll gridAttachFileList with early exit as soon as current post's attachments load
                attachments: list[Attachment] = []
                att_deadline = time.time() + 1.8
                while time.time() < att_deadline:
                    if prev_sent_at and row_sent_at and row_sent_at != prev_sent_at:
                        lbl_d_cur = find_child(
                            main_win, auto_id=self.profile.send_date_label_auto_id
                        )
                        if lbl_d_cur:
                            cur_d_txt = (
                                lbl_d_cur.window_text()
                                or getattr(lbl_d_cur.element_info, "name", "")
                                or ""
                            ).strip()
                            if cur_d_txt and cur_d_txt == prev_sent_at:
                                time.sleep(0.08)
                                continue

                    attachments = self._read_attachments(main_win, expected_count=row_file_count)
                    cur_sig = tuple((a.name, a.download_count) for a in attachments)
                    if (
                        prev_att_sig is not None
                        and cur_sig == prev_att_sig
                        and prev_sent_at != sent_at
                        and time.time() + 1.0 < att_deadline
                    ):
                        time.sleep(0.08)
                        continue
                    if len(attachments) >= row_file_count and len(attachments) > 0:
                        break
                    if attachments and time.time() + 0.35 >= att_deadline:
                        break
                    time.sleep(0.08)

                prev_sent_at = sent_at
                prev_att_sig = tuple((a.name, a.download_count) for a in attachments)

                if attachments and all(a.download_count > 0 for a in attachments):
                    consecutive_all_read += 1
                elif attachments:
                    consecutive_all_read = 0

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

    def _parse_attachment_cells(self, cells: list[Any]) -> Attachment | None:
        """Parse a single attachment row's cells into an Attachment object."""
        file_name = ""
        size_text = ""
        limit_num = 3
        count_num = 0

        for c in cells:
            c_name = getattr(c.element_info, "name", "") or ""
            val = _get_cell_value(c)
            if not val:
                continue

            if "파일명" in c_name or "파일 이름" in c_name:
                file_name = val or file_name
            elif "다운로드" in c_name and "횟수" in c_name and "제한" not in c_name:
                nums = re.findall(r"\d+", val)
                if nums:
                    count_num = int(nums[0])
                if len(nums) >= 2 and "제한" not in " ".join(
                    getattr(x.element_info, "name", "") or "" for x in cells
                ):
                    limit_num = int(nums[1])
            elif "제한" in c_name:
                nums = re.findall(r"\d+", val)
                if nums:
                    limit_num = int(nums[0])
            elif "크기" in c_name:
                size_text = val or size_text
            elif "." in val and not file_name and val not in ("Unchecked", "Checked"):
                file_name = val
            elif any(unit in val for unit in ["B", "KB", "MB", "GB"]) and not size_text:
                size_text = val

        if not file_name:
            return None
        return Attachment(
            name=file_name,
            size_text=size_text,
            download_count=count_num,
            download_limit=limit_num,
        )

    def _scroll_grid_vertical(self, grid_ctrl: Any, down: bool = True) -> None:
        """Scroll a DevExpress grid or its UcPackFileInfo container vertically without stealing focus."""
        try:
            sb_cmd = win32con.SB_LINEDOWN if down else win32con.SB_LINEUP
            win32gui.SendMessage(grid_ctrl.handle, win32con.WM_VSCROLL, sb_cmd, 0)
        except Exception:
            pass
        try:
            target_btn_name = "Line Down" if down else "Line Up"
            clicked_sb = False
            for ch in grid_ctrl.descendants():
                if getattr(ch.element_info, "control_type", "") == "Button" and target_btn_name in (
                    getattr(ch.element_info, "name", "") or ""
                ):
                    parent_h = getattr(ch.parent(), "handle", None) or grid_ctrl.handle
                    click_uia_screentoclient(parent_h, ch)
                    clicked_sb = True
                    break
            if not clicked_sb and self.app and self.main_hwnd:
                main_win = self.app.window(handle=self.main_hwnd)
                uc_pack = find_child(main_win, auto_id=self.profile.detail_panel_auto_id)
                if uc_pack:
                    for ch in uc_pack.descendants():
                        if getattr(
                            ch.element_info, "control_type", ""
                        ) == "Button" and target_btn_name in (
                            getattr(ch.element_info, "name", "") or ""
                        ):
                            parent_h = getattr(ch.parent(), "handle", None) or uc_pack.handle
                            click_uia_screentoclient(parent_h, ch)
                            break
        except Exception:
            pass

    def _read_attachments(self, main_win: Any, expected_count: int = 0) -> list[Attachment]:
        attachments_by_name: dict[str, Attachment] = {}
        try:
            lbl_att = find_child(main_win, auto_id=self.profile.attachment_count_label_auto_id)
            if lbl_att:
                lbl_txt = lbl_att.window_text() or getattr(lbl_att.element_info, "name", "") or ""
                # Ignore overall inbox summary (e.g. "받은 파일함 (0/15), 파일 20개") unless there is only 1 post
                if "받은 파일함" not in lbl_txt or "/1)" in lbl_txt:
                    m_cnt = re.search(r"(\d+)\s*개", lbl_txt)
                    if m_cnt:
                        expected_count = max(expected_count, int(m_cnt.group(1)))

            detail_grid = main_win.child_window(auto_id=self.profile.attachment_grid_auto_id)
            max_passes = 4 if expected_count > 2 else 1

            for pass_idx in range(max_passes):
                descendants = list(detail_grid.descendants())

                # Method 1: Group DataItem cells by explicit "row N" suffix in their UIA Name
                cells_by_row_idx: dict[int, list[Any]] = {}
                for c in descendants:
                    if getattr(c.element_info, "control_type", "") == "DataItem":
                        c_name = getattr(c.element_info, "name", "") or ""
                        m_row = re.search(r"\brow\s+(\d+)\s*$", c_name, re.IGNORECASE)
                        if m_row:
                            r_idx = int(m_row.group(1))
                            cells_by_row_idx.setdefault(r_idx, []).append(c)

                if cells_by_row_idx:
                    for r_idx in sorted(cells_by_row_idx.keys()):
                        att = self._parse_attachment_cells(cells_by_row_idx[r_idx])
                        if att and att.name not in attachments_by_name:
                            attachments_by_name[att.name] = att
                else:
                    # Method 2: Fallback to Custom "Row N" containers or Y-top grouping
                    row_containers = [
                        c
                        for c in descendants
                        if getattr(c.element_info, "control_type", "") == "Custom"
                        and re.match(
                            r"^Row\s+\d+$", getattr(c.element_info, "name", "") or "", re.IGNORECASE
                        )
                    ]
                    if row_containers:
                        for r in sorted(row_containers, key=lambda x: x.rectangle().top):
                            att = self._parse_attachment_cells(list(r.descendants()))
                            if att and att.name not in attachments_by_name:
                                attachments_by_name[att.name] = att
                    else:
                        raw_items = [
                            c
                            for c in descendants
                            if getattr(c.element_info, "control_type", "") in ("DataItem", "Custom")
                            and "data panel"
                            not in (getattr(c.element_info, "name", "") or "").lower()
                            and "header" not in (getattr(c.element_info, "name", "") or "").lower()
                        ]
                        seen_tops: set[int] = set()
                        for r in raw_items:
                            top = r.rectangle().top
                            if top not in seen_tops:
                                seen_tops.add(top)
                                sub = list(r.descendants()) or [r]
                                att = self._parse_attachment_cells(sub)
                                if att and att.name not in attachments_by_name:
                                    attachments_by_name[att.name] = att

                if expected_count <= 0 or len(attachments_by_name) >= expected_count:
                    break
                if pass_idx + 1 < max_passes:
                    self._scroll_grid_vertical(detail_grid, down=True)
                    time.sleep(0.1)

            if max_passes > 1 and expected_count > 2:
                try:
                    win32gui.SendMessage(
                        detail_grid.handle, win32con.WM_VSCROLL, win32con.SB_TOP, 0
                    )
                except Exception:
                    pass
        except Exception:
            pass
        return list(attachments_by_name.values())

    def _find_attachment_dl_cells(
        self, detail_grid: Any, target_file_name: str
    ) -> tuple[Any | None, Any | None]:
        """Find (focus_cell, dl_button_cell) for the row matching target_file_name."""
        descendants = list(detail_grid.descendants())

        # Method 1: Group DataItems by "row N" suffix
        cells_by_row_idx: dict[int, list[Any]] = {}
        for c in descendants:
            if getattr(c.element_info, "control_type", "") == "DataItem":
                c_name = getattr(c.element_info, "name", "") or ""
                m_row = re.search(r"\brow\s+(\d+)\s*$", c_name, re.IGNORECASE)
                if m_row:
                    cells_by_row_idx.setdefault(int(m_row.group(1)), []).append(c)

        for r_idx in sorted(cells_by_row_idx.keys()):
            row_cells = cells_by_row_idx[r_idx]
            matched = False
            focus_cell = None
            dl_cell = None
            for c in row_cells:
                c_name = getattr(c.element_info, "name", "") or ""
                val = _get_cell_value(c)
                if val and (val == target_file_name or target_file_name in val):
                    matched = True
                if (
                    "파일 크기" in c_name
                    or "크기" in c_name
                    or "파일명" in c_name
                    or "파일 이름" in c_name
                ) and focus_cell is None:
                    focus_cell = c
                if "다운로드" in c_name and "제한" not in c_name and "횟수" not in c_name:
                    dl_cell = c
            if matched and dl_cell is not None:
                return focus_cell, dl_cell

        # Method 2: Group by vertical top coordinate (excluding Data Panel / Header Panel)
        cells_by_top: dict[int, list[Any]] = {}
        for c in descendants:
            c_type = getattr(c.element_info, "control_type", "")
            c_name = getattr(c.element_info, "name", "") or ""
            if c_type in ("DataItem", "Custom") and "panel" not in c_name.lower():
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

        for top_k in sorted(cells_by_top.keys()):
            row_cells = cells_by_top[top_k]
            matched = False
            focus_cell = None
            dl_cell = None
            for c in row_cells:
                c_name = getattr(c.element_info, "name", "") or ""
                val = _get_cell_value(c)
                if val and (val == target_file_name or target_file_name in val):
                    matched = True
                if (
                    "파일 크기" in c_name
                    or "크기" in c_name
                    or "파일명" in c_name
                    or "파일 이름" in c_name
                ) and focus_cell is None:
                    focus_cell = c
                if "다운로드" in c_name and "제한" not in c_name and "횟수" not in c_name:
                    dl_cell = c
            if matched and dl_cell is not None:
                return focus_cell, dl_cell

        return None, None

    def _is_cell_in_grid_viewport(self, detail_grid: Any, cell: Any) -> bool:
        """Check whether cell's vertical center is inside detail_grid's visible client area."""
        try:
            g_rect = detail_grid.rectangle()
            c_rect = cell.rectangle()
            if c_rect.height() <= 0 or c_rect.width() <= 0:
                return False
            if g_rect.height() <= 0:
                return True
            cy = (c_rect.top + c_rect.bottom) // 2
            return bool((g_rect.top + 16) <= cy <= (g_rect.bottom - 2))
        except Exception:
            return True

    def download(self, post: InboxPost, attachment: Attachment) -> None:
        self._get_app()
        # Dismiss any modal popup left over from previous attachment download
        self.dismiss_popups(duration_sec=0.3)

        main_win = self._get_main_window()
        grid = main_win.child_window(auto_id=self.profile.inbox_grid_auto_id)
        detail_grid = main_win.child_window(auto_id=self.profile.attachment_grid_auto_id)

        # Only re-select post row in packListGridControl if not already selected
        if self._selected_post_id != post.post_id:
            row_candidates = [
                r
                for r in grid.descendants()
                if r.element_info.control_type in ("DataItem", "Custom")
                and re.match(r"^Row\s+\d+$", r.element_info.name or "", re.IGNORECASE)
            ]
            row_candidates = sorted(row_candidates, key=lambda x: x.rectangle().top)

            target_row = None
            cached_idx = self._post_row_index.get(post.post_id)
            if cached_idx is not None and 0 <= cached_idx < len(row_candidates):
                r_cand = row_candidates[cached_idx]
                r_title, _, _, _ = self._extract_post_row_summary(r_cand)
                if not r_title or r_title == post.title.strip() or post.title.strip() in r_title:
                    target_row = r_cand

            if not target_row:
                for r in row_candidates:
                    r_title, r_sender, r_sent_at, _ = self._extract_post_row_summary(r)
                    if r_title and r_sent_at:
                        if compute_post_id(r_title, r_sent_at, r_sender) == post.post_id:
                            target_row = r
                            break
                        if r_title == post.title.strip() and (
                            r_sent_at == post.sent_at.strip()
                            or post.sent_at.strip().startswith(r_sent_at)
                        ):
                            target_row = r
                            break
                    elif r_title and r_title == post.title.strip():
                        target_row = r
                        break

            if not target_row:
                for r in row_candidates:
                    for ch in r.descendants():
                        val = _get_cell_value(ch)
                        if val and post.title.strip() in val:
                            target_row = r
                            break
                    if target_row:
                        break

            if not target_row:
                for r in grid.descendants():
                    txt = (r.window_text() or r.element_info.name or "").strip()
                    if txt and post.title.strip() in txt:
                        target_row = r
                        break

            if target_row:
                click_uia_screentoclient(grid.handle, target_row)
                self._selected_post_id = post.post_id
                load_deadline = time.time() + 1.8
                while time.time() < load_deadline:
                    time.sleep(0.08)
                    _, candidate_btn = self._find_attachment_dl_cells(detail_grid, attachment.name)
                    if candidate_btn is not None:
                        break

        focus_cell, dl_btn = self._find_attachment_dl_cells(detail_grid, attachment.name)

        # If target attachment row is off-viewport (e.g. 3rd+ attachment in 2-row grid), scroll it into view
        if dl_btn is not None and not self._is_cell_in_grid_viewport(detail_grid, dl_btn):
            try:
                dl_btn.iface_scroll_item.ScrollIntoView()
                time.sleep(0.08)
            except Exception:
                pass

        if dl_btn is None or not self._is_cell_in_grid_viewport(detail_grid, dl_btn):
            for _ in range(6):
                self._scroll_grid_vertical(detail_grid, down=True)
                time.sleep(0.08)
                focus_cell, dl_btn = self._find_attachment_dl_cells(detail_grid, attachment.name)
                if dl_btn is not None and self._is_cell_in_grid_viewport(detail_grid, dl_btn):
                    break

        if dl_btn is None or not self._is_cell_in_grid_viewport(detail_grid, dl_btn):
            for _ in range(6):
                self._scroll_grid_vertical(detail_grid, down=False)
                time.sleep(0.08)
                focus_cell, dl_btn = self._find_attachment_dl_cells(detail_grid, attachment.name)
                if dl_btn is not None and self._is_cell_in_grid_viewport(detail_grid, dl_btn):
                    break

        if dl_btn:
            # UcPackFileInfo gridView2_RowCellClick triggers download on a single click on dl_btn
            click_uia_screentoclient(detail_grid.handle, dl_btn)
        else:
            btn_all_dl = (
                find_child(main_win, auto_id=self.profile.download_all_btn_auto_id)
                if len(post.attachments) == 1
                else None
            )
            if btn_all_dl:
                post_click_hwnd(btn_all_dl.handle)
            else:
                raise Es0Error(
                    "E_UI_NOT_FOUND", f"Download button for '{attachment.name}' not found"
                )

        # Poll for confirmation/completion popups with fast interval
        time.sleep(0.2)
        self.dismiss_popups(duration_sec=0.8)

    def list_sent(self, limit: int = 20) -> list[SentPost]:
        self._switch_nav_menu(self.profile.nav_sent)
        main_win = self._get_main_window()
        grid = main_win.child_window(auto_id=self.profile.inbox_grid_auto_id)
        if not grid.exists(timeout=self.profile.ui_timeout_sec):
            raise Es0Error(
                "E_UI_TIMEOUT",
                f"보낸 파일함 그리드를 {self.profile.ui_timeout_sec}초 내에 찾지 못함",
                details={"screen": "main", "selector": self.profile.inbox_grid_auto_id},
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
                    and "data panel" not in (c.element_info.name or "").lower()
                    and "header" not in (c.element_info.name or "").lower()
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
            time.sleep(0.15)

        sent_posts: list[SentPost] = []
        for row in rows[:limit]:
            try:
                title = ""
                sent_at = ""
                approval_raw = ""
                file_count = 1

                for c in row.descendants():
                    c_name = c.element_info.name or ""
                    clean_v = _get_cell_value(c)
                    if not clean_v or clean_v in ("Unchecked", "Checked", "선택", "첨부"):
                        continue

                    if "제목" in c_name:
                        title = clean_v
                    elif "상태" in c_name or "결재" in c_name:
                        approval_raw = clean_v
                    elif "날짜" in c_name or "일자" in c_name or "일시" in c_name:
                        sent_at = clean_v
                    elif "개수" in c_name or "첨부" in c_name:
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
            if c.element_info.automation_id == self.profile.ribbon_auto_id:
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
            time.sleep(0.15)

        download_dir = Path.home() / "Downloads"
        session_timeout = 999

        if not popup_hwnd:
            return FtcSettings(
                download_dir=download_dir,
                session_timeout_min=session_timeout,
            )

        popup = app.window(handle=popup_hwnd)

        try:
            tab_container = find_child(popup, auto_id=self.profile.settings_tab_ctrl_auto_id)
            tab_hwnd = tab_container.handle if tab_container else popup_hwnd

            # Read session timeout
            try:
                session_tab = find_child(popup, name=self.profile.settings_tab_session_name)
                if session_tab:
                    click_uia_screentoclient(tab_hwnd, session_tab)
                    time.sleep(0.25)
                timeout_edit = find_child(
                    popup, auto_id=self.profile.settings_session_timeout_auto_id
                )
                if timeout_edit:
                    val_text = timeout_edit.window_text()
                    if val_text.isdigit():
                        session_timeout = int(val_text)
            except Exception:
                pass

            # Read download path
            try:
                path_tab = find_child(popup, name=self.profile.settings_tab_download_name)
                if path_tab:
                    click_uia_screentoclient(tab_hwnd, path_tab)
                    time.sleep(0.25)
                path_edit = find_child(popup, auto_id=self.profile.settings_download_path_auto_id)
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
                        self._save_cached_download_dir(download_dir)
            except Exception:
                pass
        finally:
            # Close dialog without saving
            try:
                cancel_btn = find_child(popup, auto_id=self.profile.settings_cancel_btn_auto_id)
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
            if c.element_info.automation_id == self.profile.ribbon_auto_id:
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
            time.sleep(0.15)

        if not popup_hwnd:
            raise Es0Error("E_UI_TIMEOUT", "Settings popup (FrmModify) did not appear")

        popup = app.window(handle=popup_hwnd)
        tab_container = find_child(popup, auto_id=self.profile.settings_tab_ctrl_auto_id)
        tab_hwnd = tab_container.handle if tab_container else popup_hwnd

        if session_timeout is not None:
            try:
                session_tab = find_child(popup, name=self.profile.settings_tab_session_name)
                if session_tab:
                    click_uia_screentoclient(tab_hwnd, session_tab)
                    time.sleep(0.25)
                timeout_edit = find_child(
                    popup, auto_id=self.profile.settings_session_timeout_auto_id
                )
                if timeout_edit:
                    set_devexpress_text(timeout_edit.handle, str(session_timeout))
            except Exception as e:
                raise Es0Error("E_UI_NOT_FOUND", f"Failed to modify session timeout: {e}") from e

        if download_dir is not None:
            try:
                path_tab = find_child(popup, name=self.profile.settings_tab_download_name)
                if path_tab:
                    click_uia_screentoclient(tab_hwnd, path_tab)
                    time.sleep(0.25)
                path_edit = find_child(popup, auto_id=self.profile.settings_download_path_auto_id)
                if path_edit:
                    set_devexpress_text(path_edit.handle, str(download_dir))
                    self._save_cached_download_dir(download_dir)
            except Exception as e:
                raise Es0Error("E_UI_NOT_FOUND", f"Failed to modify download path: {e}") from e

        # Click save button
        save_btn = find_child(popup, auto_id=self.profile.settings_save_btn_auto_id)
        if save_btn:
            post_click_hwnd(save_btn.handle)
        time.sleep(0.4)
        self.dismiss_popups(duration_sec=0.6)

        # Close if still open
        if win32gui.IsWindow(popup_hwnd):
            cancel_btn = find_child(popup, auto_id=self.profile.settings_cancel_btn_auto_id)
            if cancel_btn:
                post_click_hwnd(cancel_btn.handle)
            else:
                win32gui.PostMessage(popup_hwnd, win32con.WM_CLOSE, 0, 0)

        close_deadline = time.time() + 3.0
        while time.time() < close_deadline and win32gui.IsWindow(popup_hwnd):
            time.sleep(0.1)

        return self.get_settings()

    def dump_ui(self) -> dict[str, Any]:
        app = self._get_app()
        main_win = self._get_main_window()
        tree: dict[str, Any] = {
            "profile": self.profile.name,
            "title": main_win.window_text(),
            "handle": main_win.handle,
            "children": [],
            "descendants": [],
            "windows": [],
        }

        try:
            for ch in main_win.children():
                tree["children"].append(
                    {
                        "auto_id": getattr(ch.element_info, "automation_id", ""),
                        "name": getattr(ch.element_info, "name", ""),
                        "title": ch.window_text(),
                        "control_type": getattr(ch.element_info, "control_type", ""),
                        "class_name": ch.class_name(),
                    }
                )
            for desc in list(main_win.descendants())[:300]:
                auto_id = getattr(desc.element_info, "automation_id", "") or ""
                name = getattr(desc.element_info, "name", "") or ""
                if auto_id or name:
                    tree["descendants"].append(
                        {
                            "auto_id": auto_id,
                            "name": name,
                            "title": desc.window_text(),
                            "control_type": getattr(desc.element_info, "control_type", ""),
                            "class_name": desc.class_name(),
                        }
                    )
            for w in app.windows():
                tree["windows"].append(
                    {
                        "auto_id": getattr(w.element_info, "automation_id", ""),
                        "title": w.window_text(),
                        "handle": w.handle,
                        "class_name": w.class_name(),
                    }
                )
        except Exception as e:
            tree["error"] = str(e)

        return tree
