"""Win32 API helpers for DevExpress text injection and non-intrusive clicks."""

from __future__ import annotations

import ctypes
import re
import time
from typing import Any

import win32clipboard
import win32con
import win32gui
import win32process

user32 = ctypes.windll.user32


def is_hung_window(hwnd: int) -> bool:
    """Check if window is hung using IsHungAppWindow."""
    return bool(user32.IsHungAppWindow(hwnd))


def set_devexpress_text(parent_hwnd: int, text: str) -> bool:
    """
    Inject text into DevExpress TextEdit/PasswordTextEdit child EDIT control
    and trigger EN_CHANGE and EN_UPDATE notifications.
    """
    children: list[int] = []

    def enum_cb(ch: int, _: Any) -> bool:
        children.append(ch)
        return True

    try:
        win32gui.EnumChildWindows(parent_hwnd, enum_cb, None)
    except Exception:
        pass

    for ch in children:
        cls_name = (win32gui.GetClassName(ch) or "").upper()
        if "EDIT" in cls_name:
            win32gui.SendMessage(ch, win32con.WM_SETTEXT, 0, str(text))  # type: ignore[arg-type]
            ctrl_id = win32gui.GetDlgCtrlID(ch)
            win32gui.SendMessage(
                parent_hwnd, win32con.WM_COMMAND, (win32con.EN_CHANGE << 16) | ctrl_id, ch
            )
            win32gui.SendMessage(
                parent_hwnd, win32con.WM_COMMAND, (win32con.EN_UPDATE << 16) | ctrl_id, ch
            )
            return True

    # If no child EDIT, try setting directly on parent_hwnd
    win32gui.SendMessage(parent_hwnd, win32con.WM_SETTEXT, 0, str(text))  # type: ignore[arg-type]
    return True


def post_click_hwnd(hwnd: int) -> None:
    """Non-blocking asynchronous click on HWND using PostMessage."""
    try:
        r = win32gui.GetWindowRect(hwnd)
        w = r[2] - r[0]
        h = r[3] - r[1]
        lparam = ((h // 2) << 16) | (w // 2)
        win32gui.PostMessage(hwnd, win32con.WM_LBUTTONDOWN, win32con.MK_LBUTTON, lparam)
        time.sleep(0.03)
        win32gui.PostMessage(hwnd, win32con.WM_LBUTTONUP, 0, lparam)
    except Exception:
        pass


def click_uia_screentoclient(target_hwnd: int, uia_elem: Any) -> None:
    """Click UIA element relative to target_hwnd client coordinates via PostMessage."""
    rect = uia_elem.rectangle()
    cx = (rect.left + rect.right) // 2
    cy = (rect.top + rect.bottom) // 2
    c_pt = win32gui.ScreenToClient(target_hwnd, (cx, cy))
    lparam = ((c_pt[1] & 0xFFFF) << 16) | (c_pt[0] & 0xFFFF)
    win32gui.PostMessage(target_hwnd, win32con.WM_LBUTTONDOWN, win32con.MK_LBUTTON, lparam)
    time.sleep(0.03)
    win32gui.PostMessage(target_hwnd, win32con.WM_LBUTTONUP, 0, lparam)


def set_clipboard_text(text: str) -> None:
    """Set text to OS clipboard using Win32 API."""
    for _ in range(5):
        try:
            win32clipboard.OpenClipboard()
            try:
                win32clipboard.EmptyClipboard()  # type: ignore[no-untyped-call]
                win32clipboard.SetClipboardData(win32con.CF_UNICODETEXT, text)  # type: ignore[no-untyped-call]
                return
            finally:
                win32clipboard.CloseClipboard()  # type: ignore[no-untyped-call]
        except Exception:
            time.sleep(0.1)
    raise RuntimeError("Failed to open clipboard after 5 retries")


_FORM_AND_MAIN_TITLE_KEYWORDS = (
    "님의 인터넷망",
    "님의 업무망",
    "자료전송 클라이언트",
    "자료교환 클라이언트",
    "정보 변경",
    "내게 파일 보내기",
    "파일 보내기",
    "로그인",
)

_DEFAULT_WINDOW_CLASSES = ("FrmFtcClientMain", "FrmLogin", "FrmModify", "FrmPackFilePop")


def _get_window_classes(profile: Any | None) -> tuple[str, ...]:
    """Get non-generic form window class names from profile or use defaults."""
    if profile:
        raw_classes = (
            getattr(profile, "main_window_class", "FrmFtcClientMain"),
            getattr(profile, "login_window_class", "FrmLogin"),
            getattr(profile, "modify_popup_class", "FrmModify"),
            getattr(profile, "send_popup_class", "FrmPackFilePop"),
        )
        specific = tuple(c for c in raw_classes if c and not c.startswith("WindowsForms10."))
        if specific:
            return specific
    return _DEFAULT_WINDOW_CLASSES


def _is_main_or_form_window(
    hwnd: int,
    cls_name: str,
    win_title: str,
    children_count: int | None = None,
    profile: Any | None = None,
) -> bool:
    """Return True if hwnd is the FTC main window, login/send/modify form, or file dialog."""
    if any(skip_cls in cls_name for skip_cls in _get_window_classes(profile)):
        return True
    if any(skip_t in win_title for skip_t in _FORM_AND_MAIN_TITLE_KEYWORDS):
        return True
    if win_title in ("열기", "Open", "파일 열기", "다른 이름으로 저장", "폴더 찾아보기"):
        return True

    is_dialog_cls = cls_name == "#32770" or "Dialog" in cls_name
    if not is_dialog_cls:
        try:
            if win32gui.IsIconic(hwnd):
                return True
            r = win32gui.GetWindowRect(hwnd)
            w = r[2] - r[0]
            h = r[3] - r[1]
            if w > 680 or h > 460:
                return True
            if any(k in win_title for k in ("자료전송", "자료교환", "i-oneNet")) and (
                w > 480 or h > 320
            ):
                return True
        except Exception:
            pass
        if children_count is not None and children_count > 15:
            return True
    return False


def handle_modal_popups(
    pid: int,
    allowed_buttons: list[str] | None = None,
    exclude_hwnds: set[int] | None = None,
    profile: Any | None = None,
) -> list[str]:
    """Find and handle any modal/alert/completion dialogs belonging to FTC process."""
    if allowed_buttons is None:
        allowed_buttons = ["확인", "예", "OK", "닫기", "전송", "Yes", "Close"]

    excluded = exclude_hwnds or set()
    handled_messages: list[str] = []

    alert_title_keywords = (
        "다운로드",
        "완료",
        "전송 완료",
        "전송 실패",
        "전송 확인",
        "확인",
        "알림",
        "안내",
        "경고",
        "오류",
        "실패",
        "성공",
        "클립보드",
        "메시지",
        "Message",
        "Error",
        "Warning",
        "Info",
        "Confirm",
    )

    def enum_windows_callback(hwnd: int, _: Any) -> bool:
        if hwnd in excluded:
            return True
        if not win32gui.IsWindow(hwnd) or not win32gui.IsWindowVisible(hwnd):
            return True
        try:
            if win32gui.IsIconic(hwnd):
                return True
        except Exception:
            pass
        _, win_pid = win32process.GetWindowThreadProcessId(hwnd)
        if win_pid != pid:
            return True

        cls_name = win32gui.GetClassName(hwnd) or ""
        win_title = (win32gui.GetWindowText(hwnd) or "").strip()

        if _is_main_or_form_window(hwnd, cls_name, win_title, profile=profile):
            return True

        is_dialog_cls = cls_name == "#32770" or "Dialog" in cls_name
        has_alert_title = any(k in win_title for k in alert_title_keywords)

        is_small_popup = False
        try:
            r = win32gui.GetWindowRect(hwnd)
            w = r[2] - r[0]
            h = r[3] - r[1]
            if 50 <= w <= 680 and 50 <= h <= 460 and "WindowsForms" in cls_name:
                is_small_popup = True
        except Exception:
            pass

        if is_dialog_cls or has_alert_title or is_small_popup:
            children: list[int] = []

            def ch_cb(ch: int, _: Any) -> bool:
                children.append(ch)
                return True

            try:
                win32gui.EnumChildWindows(hwnd, ch_cb, None)
            except Exception:
                pass

            # Never treat a complex form or main window (> 15 child controls) as an alert popup
            if _is_main_or_form_window(
                hwnd, cls_name, win_title, children_count=len(children), profile=profile
            ):
                return True

            msg_parts = [win_title] if win_title else []
            button_keywords_lower = {
                "확인",
                "예",
                "아니오",
                "취소",
                "닫기",
                "전송",
                "덮어쓰기",
                "저장",
                "ok",
                "yes",
                "no",
                "cancel",
                "close",
            }
            has_cancel_btn = False
            for ch in children:
                ch_cls = (win32gui.GetClassName(ch) or "").upper()
                if "EDIT" in ch_cls:
                    continue
                st_text = (win32gui.GetWindowText(ch) or "").strip()
                if not st_text:
                    continue
                clean_st = re.sub(r"\(&[A-Za-z]\)|\([A-Za-z]\)|&", "", st_text).strip()
                if clean_st.lower() in ("취소", "cancel"):
                    has_cancel_btn = True
                if "STATIC" in ch_cls or clean_st.lower() not in button_keywords_lower:
                    if st_text not in msg_parts:
                        msg_parts.append(st_text)

            full_msg = " | ".join(p for p in msg_parts if p)

            # If dialog asks whether to open download folder, click "아니오" / "No" to avoid opening Explorer
            is_folder_query = any(
                k in full_msg for k in ["폴더를 여시겠습니까", "저장 폴더", "폴더 열기"]
            )
            target_btns = (
                ["아니오", "No", "취소", "Cancel", "닫기", "Close"]
                if is_folder_query
                else list(
                    dict.fromkeys(
                        [
                            *allowed_buttons,
                            "닫기",
                            "확인",
                            "예",
                            "덮어쓰기",
                            "저장",
                            "OK",
                            "Close",
                            "Yes",
                        ]
                    )
                )
            )

            clicked = False
            # Pass 1: exact button text match (avoids matching labels like '전송 확인' or '결재예외')
            for ch in children:
                b_text = (win32gui.GetWindowText(ch) or "").strip()
                ch_cls = (win32gui.GetClassName(ch) or "").upper()
                if "STATIC" in ch_cls or "EDIT" in ch_cls:
                    continue
                try:
                    if bool(user32.IsWindow(ch)) and not win32gui.IsWindowEnabled(ch):
                        continue
                except Exception:
                    pass
                clean_b = re.sub(r"\(&[A-Za-z]\)|\([A-Za-z]\)|&", "", b_text).strip()
                if clean_b and "열기" not in clean_b:
                    if any(clean_b.lower() == tb.lower() for tb in target_btns):
                        win32gui.PostMessage(ch, win32con.BM_CLICK, 0, 0)
                        post_click_hwnd(ch)
                        win32gui.PostMessage(ch, win32con.WM_KEYDOWN, win32con.VK_RETURN, 0)
                        win32gui.PostMessage(ch, win32con.WM_KEYUP, win32con.VK_RETURN, 0)
                        clicked = True
                        break

            # Pass 2: fallback to multi-char prefix/substring or standard Win32 IDOK/IDYES button
            if not clicked:
                for ch in children:
                    b_text = (win32gui.GetWindowText(ch) or "").strip()
                    ch_cls = (win32gui.GetClassName(ch) or "").upper()
                    ctrl_id = win32gui.GetDlgCtrlID(ch)
                    if "STATIC" in ch_cls or "EDIT" in ch_cls:
                        continue
                    try:
                        if bool(user32.IsWindow(ch)) and not win32gui.IsWindowEnabled(ch):
                            continue
                    except Exception:
                        pass
                    clean_b = re.sub(r"\(&[A-Za-z]\)|\([A-Za-z]\)|&", "", b_text).strip()
                    is_match = False
                    if (
                        clean_b
                        and len(clean_b) <= 10
                        and "열기" not in clean_b
                        and clean_b != win_title
                    ):
                        if any(tb.lower() in clean_b.lower() for tb in target_btns if len(tb) >= 2):
                            is_match = True
                    elif (
                        not is_folder_query
                        and "BUTTON" in ch_cls
                        and ctrl_id in (1, 6)
                        and not clean_b
                    ):
                        is_match = True

                    if is_match:
                        win32gui.PostMessage(ch, win32con.BM_CLICK, 0, 0)
                        post_click_hwnd(ch)
                        win32gui.PostMessage(ch, win32con.WM_KEYDOWN, win32con.VK_RETURN, 0)
                        win32gui.PostMessage(ch, win32con.WM_KEYUP, win32con.VK_RETURN, 0)
                        clicked = True
                        break

            # Do not abort an in-progress download/transfer dialog whose button is still '취소'
            if (
                not clicked
                and not is_folder_query
                and "하시겠습니까" not in full_msg
                and "완료" not in full_msg
                and (
                    has_cancel_btn
                    or any(k in full_msg for k in ("다운로드 중", "전송 중", "진행 중"))
                )
            ):
                return True

            handled_messages.append(full_msg)

            if not clicked:
                win32gui.PostMessage(hwnd, win32con.WM_COMMAND, 7 if is_folder_query else 1, 0)
                win32gui.PostMessage(hwnd, win32con.WM_KEYDOWN, win32con.VK_RETURN, 0)
                win32gui.PostMessage(hwnd, win32con.WM_KEYUP, win32con.VK_RETURN, 0)
                if "하시겠습니까" not in full_msg:
                    win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
            elif (
                any(k in full_msg for k in ("완료", "다운로드", "알림", "안내"))
                and "하시겠습니까" not in full_msg
            ):
                time.sleep(0.05)
                if win32gui.IsWindow(hwnd) and win32gui.IsWindowVisible(hwnd):
                    win32gui.PostMessage(hwnd, win32con.WM_COMMAND, 1, 0)
                    win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
        return True

    try:
        win32gui.EnumWindows(enum_windows_callback, None)
    except Exception:
        pass

    return handled_messages


def has_visible_popup_windows(
    pid: int, exclude_hwnds: set[int] | None = None, profile: Any | None = None
) -> bool:
    """Return True if any non-main alert or progress popup window is currently visible for pid."""
    excluded = exclude_hwnds or set()
    found = False

    def enum_cb(hwnd: int, _: Any) -> bool:
        nonlocal found
        if hwnd in excluded:
            return True
        if not win32gui.IsWindow(hwnd) or not win32gui.IsWindowVisible(hwnd):
            return True
        try:
            if win32gui.IsIconic(hwnd):
                return True
        except Exception:
            pass
        _, win_pid = win32process.GetWindowThreadProcessId(hwnd)
        if win_pid != pid:
            return True
        cls_name = win32gui.GetClassName(hwnd) or ""
        win_title = (win32gui.GetWindowText(hwnd) or "").strip()
        if _is_main_or_form_window(hwnd, cls_name, win_title, profile=profile):
            return True
        found = True
        return False

    try:
        win32gui.EnumWindows(enum_cb, None)
    except Exception:
        pass
    return found


def cleanup_ftc_windows(
    pid: int,
    main_hwnd: int = 0,
    window_mode: str = "minimized",
    profile: Any | None = None,
) -> None:
    """Close all remaining alert/popup windows for FTC PID and minimize the main window."""
    exclude = {main_hwnd} if main_hwnd else set()
    empty_streak = 0
    for _ in range(12):
        popups = handle_modal_popups(
            pid,
            allowed_buttons=["확인", "예", "OK", "닫기", "Yes", "Close"],
            exclude_hwnds=exclude,
            profile=profile,
        )
        if not popups and not has_visible_popup_windows(
            pid, exclude_hwnds=exclude, profile=profile
        ):
            empty_streak += 1
            if empty_streak >= 2:
                break
        else:
            empty_streak = 0
        time.sleep(0.12)

    detected_main_hwnd = main_hwnd

    # Force close any lingering non-main visible popups belonging to FTC process
    def close_lingering_cb(hwnd: int, _: Any) -> bool:
        nonlocal detected_main_hwnd
        if not win32gui.IsWindow(hwnd) or not win32gui.IsWindowVisible(hwnd):
            return True
        _, win_pid = win32process.GetWindowThreadProcessId(hwnd)
        if win_pid != pid:
            return True
        if hwnd == main_hwnd:
            return True
        title = (win32gui.GetWindowText(hwnd) or "").strip()
        cls_name = win32gui.GetClassName(hwnd) or ""
        if "FrmFtcClientMain" in cls_name or any(
            k in title for k in ("자료교환", "자료전송", "님의 인터넷망", "님의 업무망", "i-oneNet")
        ):
            if not detected_main_hwnd:
                detected_main_hwnd = hwnd
            return True
        if _is_main_or_form_window(hwnd, cls_name, title, profile=profile):
            return True
        try:
            win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
        except Exception:
            pass
        return True

    try:
        win32gui.EnumWindows(close_lingering_cb, None)
    except Exception:
        pass

    # Minimize main window so FTC does not clutter the screen after completion
    if detected_main_hwnd and win32gui.IsWindow(detected_main_hwnd):
        try:
            if window_mode in ("offscreen", "minimized", "normal"):
                win32gui.ShowWindow(detected_main_hwnd, win32con.SW_SHOWMINNOACTIVE)
        except Exception:
            pass
