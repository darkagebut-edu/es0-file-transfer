"""Win32 API helpers for DevExpress text injection and non-intrusive clicks."""

from __future__ import annotations

import ctypes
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


def handle_modal_popups(pid: int, allowed_buttons: list[str] | None = None) -> list[str]:
    """Find and handle any modal dialogs (#32770) belonging to FTC process."""
    if allowed_buttons is None:
        allowed_buttons = ["확인", "예", "OK", "닫기", "전송"]

    handled_messages: list[str] = []

    def enum_windows_callback(hwnd: int, _: Any) -> bool:
        if not win32gui.IsWindow(hwnd) or not win32gui.IsWindowVisible(hwnd):
            return True
        _, win_pid = win32process.GetWindowThreadProcessId(hwnd)
        if win_pid != pid:
            return True

        cls_name = win32gui.GetClassName(hwnd) or ""
        if cls_name == "#32770" or "Dialog" in cls_name:
            children: list[int] = []

            def ch_cb(ch: int, _: Any) -> bool:
                children.append(ch)
                return True

            win32gui.EnumChildWindows(hwnd, ch_cb, None)

            msg_parts = [win32gui.GetWindowText(hwnd) or ""]
            for ch in children:
                ch_cls = (win32gui.GetClassName(ch) or "").upper()
                if "STATIC" in ch_cls:
                    st_text = win32gui.GetWindowText(ch) or ""
                    if st_text:
                        msg_parts.append(st_text)

            full_msg = " | ".join(p for p in msg_parts if p)
            handled_messages.append(full_msg)

            # If dialog asks whether to open download folder, click "아니오" / "No" to avoid opening Explorer
            is_folder_query = any(
                k in full_msg for k in ["폴더를 여시겠습니까", "저장 폴더", "폴더 열기"]
            )

            clicked = False
            if is_folder_query:
                for ch in children:
                    b_text = win32gui.GetWindowText(ch) or ""
                    ch_cls = (win32gui.GetClassName(ch) or "").upper()
                    if ("BUTTON" in ch_cls or b_text) and any(
                        b in b_text for b in ["아니오", "No", "취소", "Cancel", "닫기"]
                    ):
                        win32gui.PostMessage(ch, win32con.BM_CLICK, 0, 0)
                        post_click_hwnd(ch)
                        clicked = True
                        break

            if not clicked:
                for ch in children:
                    b_text = win32gui.GetWindowText(ch) or ""
                    ch_cls = (win32gui.GetClassName(ch) or "").upper()
                    if "BUTTON" in ch_cls or any(b in b_text for b in allowed_buttons):
                        if any(b in b_text for b in allowed_buttons):
                            win32gui.PostMessage(ch, win32con.BM_CLICK, 0, 0)
                            post_click_hwnd(ch)
                            clicked = True
                            break

            if not clicked:
                win32gui.PostMessage(hwnd, win32con.WM_COMMAND, 7 if is_folder_query else 1, 0)
        return True

    try:
        win32gui.EnumWindows(enum_windows_callback, None)
    except Exception:
        pass

    return handled_messages
