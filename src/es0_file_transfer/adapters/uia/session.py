"""FTC session lifecycle, process launch, login, and window mode management."""

from __future__ import annotations

import subprocess
import time
from typing import Any

import win32con
import win32gui
import win32process
from pywinauto import Application

from es0_file_transfer.adapters.uia.profiles.base import UiProfile
from es0_file_transfer.adapters.uia.win32 import (
    handle_modal_popups,
    is_hung_window,
    post_click_hwnd,
    set_devexpress_text,
)
from es0_file_transfer.core.errors import Es0Error
from es0_file_transfer.infra.config import AppConfig
from es0_file_transfer.ports.driver import SessionInfo


def find_ftc_processes(
    exe_name: str = "FTC_Client_Main.exe", profile: UiProfile | None = None
) -> list[int]:
    """Find running FTC process PIDs."""
    pids: list[int] = []

    login_cls = (
        profile.login_window_class
        if profile and not profile.login_window_class.startswith("WindowsForms10.")
        else "FrmLogin"
    )
    main_cls = (
        profile.main_window_class
        if profile and not profile.main_window_class.startswith("WindowsForms10.")
        else "FrmFtcClientMain"
    )

    def enum_callback(hwnd: int, _: Any) -> bool:
        if win32gui.IsWindow(hwnd):
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            title = win32gui.GetWindowText(hwnd) or ""
            cls_name = win32gui.GetClassName(hwnd) or ""
            if (
                login_cls in cls_name
                or main_cls in cls_name
                or "자료전송" in title
                or "자료교환" in title
                or "로그인" in title
            ):
                if pid not in pids:
                    pids.append(pid)
        return True

    try:
        win32gui.EnumWindows(enum_callback, None)
    except Exception:
        pass

    if not pids:
        # Check by tasklist or wmi if window enum didn't find it
        try:
            out = subprocess.check_output(
                ["tasklist", "/FI", f"IMAGENAME eq {exe_name}", "/FO", "CSV", "/NH"],
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            for line in out.strip().splitlines():
                parts = line.split('","')
                if len(parts) >= 2:
                    p_str = parts[1].replace('"', "")
                    try:
                        pids.append(int(p_str))
                    except ValueError:
                        pass
        except Exception:
            pass

    return pids


def apply_window_mode(hwnd: int, mode: str, for_active_ui: bool = False) -> None:
    """Apply window mode without stealing focus."""
    if not hwnd or not win32gui.IsWindow(hwnd):
        return

    if for_active_ui:
        # Coordinate-based UIA clicks require non-iconic client area during command execution;
        # cleanup() minimizes the window back to taskbar as soon as the command completes.
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_SHOWNOACTIVATE)
            time.sleep(0.1)
        if mode == "offscreen":
            win32gui.ShowWindow(hwnd, win32con.SW_SHOWNOACTIVATE)
            win32gui.SetWindowPos(
                hwnd,
                0,
                -2500,
                -2500,
                0,
                0,
                win32con.SWP_NOSIZE | win32con.SWP_NOACTIVATE | win32con.SWP_NOZORDER,
            )
        return

    if mode == "minimized":
        win32gui.ShowWindow(hwnd, win32con.SW_SHOWMINNOACTIVE)
    elif mode == "offscreen":
        win32gui.ShowWindow(hwnd, win32con.SW_SHOWNOACTIVATE)
        win32gui.SetWindowPos(
            hwnd,
            0,
            -2500,
            -2500,
            0,
            0,
            win32con.SWP_NOSIZE | win32con.SWP_NOACTIVATE | win32con.SWP_NOZORDER,
        )
    elif mode == "normal":
        win32gui.ShowWindow(hwnd, win32con.SW_SHOWNOACTIVATE)


def ensure_ftc_session(
    config: AppConfig, profile: UiProfile
) -> tuple[Application, int, SessionInfo]:
    """
    Ensure FTC client is running, logged in, and in desired window mode.
    Returns (app, main_hwnd, SessionInfo).
    """
    program_path = config.ftc.program_path
    if not program_path.exists():
        raise Es0Error(
            "E_CONFIG",
            f"FTC executable not found at '{program_path}'",
            hint="Check ftc.program_path in config.ini or specify --config",
        )

    pids = find_ftc_processes(program_path.name, profile)
    app: Application | None = None
    target_pid: int | None = None

    if pids:
        target_pid = pids[0]
        # Check if hung or tray-only (windowless)
        try:
            test_app = Application(backend="uia").connect(process=target_pid, timeout=5)
            has_usable_win = False
            is_hung = False
            try:
                for w in test_app.windows():
                    autoid = getattr(w.element_info, "automation_id", "") or ""
                    txt = w.window_text() or ""
                    if (
                        autoid in (profile.main_auto_id, profile.login_auto_id)
                        or "자료교환" in txt
                        or "자료전송" in txt
                        or "로그인" in txt
                    ):
                        has_usable_win = True
                        if is_hung_window(w.handle):
                            is_hung = True
                        break
            except Exception:
                pass

            if is_hung or not has_usable_win:
                if config.behavior.kill_hung_instance:
                    subprocess.run(
                        ["taskkill", "/F", "/PID", str(target_pid)],
                        check=False,
                        stdin=subprocess.DEVNULL,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        creationflags=subprocess.CREATE_NO_WINDOW,
                    )
                    time.sleep(0.5)
                    target_pid = None
                elif is_hung:
                    raise Es0Error("E_LEGACY_HUNG", "FTC client is hung", retryable=True)
                else:
                    target_pid = None

            if target_pid:
                app = test_app
        except Es0Error:
            raise
        except Exception:
            target_pid = None

    if not target_pid:
        # Launch FTC with standard handles detached so child never blocks caller pipes
        work_dir = str(program_path.parent)
        try:
            creationflags = getattr(subprocess, "DETACHED_PROCESS", 0x00000008) | getattr(
                subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200
            )
            proc = subprocess.Popen(
                [str(program_path)],
                cwd=work_dir,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                close_fds=True,
                creationflags=creationflags,
            )
            target_pid = proc.pid
            time.sleep(0.8)
            app = Application(backend="uia").connect(
                process=target_pid, timeout=config.behavior.login_timeout_sec
            )
        except Exception as e:
            raise Es0Error(
                "E_LEGACY_LAUNCH", f"Failed to launch FTC client: {e}", retryable=True
            ) from e

    # Now wait for either FrmFtcClientMain or FrmLogin
    assert app is not None
    deadline = time.time() + config.behavior.login_timeout_sec
    main_win = None
    login_win = None

    while time.time() < deadline:
        try:
            for w in app.windows():
                autoid = getattr(w.element_info, "automation_id", "") or ""
                txt = w.window_text() or ""
                if autoid == profile.main_auto_id or "자료교환" in txt or "자료전송" in txt:
                    main_win = w
                    break
                if autoid == profile.login_auto_id or "로그인" in txt:
                    login_win = w
                    break
        except Exception:
            pass

        if main_win or login_win:
            break
        time.sleep(0.2)

    if not main_win and not login_win:
        raise Es0Error(
            "E_LEGACY_LAUNCH",
            f"FTC did not display login or main window within {config.behavior.login_timeout_sec}s",
            retryable=True,
        )

    # Perform login if FrmLogin is showing
    if login_win and not main_win:
        if not config.ftc.user_id or not config.ftc.user_pw:
            raise Es0Error(
                "E_AUTH",
                "user_id or user_pw is missing in config.ini for FTC login",
                hint="Check user_id and user_pw in config.ini",
            )

        try:
            id_ctrl = None
            pw_ctrl = None
            login_btn = None
            for c in login_win.descendants():
                info = c.element_info
                if info.automation_id == profile.login_id_input_auto_id:
                    id_ctrl = c
                elif info.automation_id == profile.login_pw_input_auto_id:
                    pw_ctrl = c
                elif info.automation_id == profile.login_button_auto_id:
                    login_btn = c

            if not id_ctrl or not pw_ctrl or not login_btn:
                raise Es0Error("E_AUTH", "Failed to locate login controls in FrmLogin")

            set_devexpress_text(id_ctrl.handle, config.ftc.user_id)
            set_devexpress_text(pw_ctrl.handle, config.ftc.user_pw)
            time.sleep(0.15)

            post_click_hwnd(login_btn.handle)
        except Exception as e:
            if isinstance(e, Es0Error):
                raise
            raise Es0Error("E_AUTH", f"Failed to inject login credentials: {e}") from e

        # Wait for main window or auth error dialog
        login_deadline = time.time() + 30
        while time.time() < login_deadline:
            try:
                for w in app.windows():
                    autoid = getattr(w.element_info, "automation_id", "") or ""
                    txt = w.window_text() or ""
                    if autoid == profile.main_auto_id or "자료교환" in txt or "자료전송" in txt:
                        main_win = w
                        break
            except Exception:
                pass

            if main_win:
                break

            popups = handle_modal_popups(target_pid, profile=profile)
            if any("오류" in p or "실패" in p or "비밀번호" in p for p in popups):
                raise Es0Error(
                    "E_AUTH", f"FTC login failed with popup: {popups}", hint="Check password"
                )
            time.sleep(0.25)

        if not main_win:
            raise Es0Error(
                "E_AUTH",
                "FTC login timed out or failed to reach main window",
                hint="Check user credentials",
            )

    # Clear lingering popups and prepare window for UIA interaction
    assert main_win is not None
    main_hwnd = main_win.handle
    handle_modal_popups(target_pid, exclude_hwnds={main_hwnd}, profile=profile)
    apply_window_mode(main_hwnd, config.behavior.window_mode, for_active_ui=True)

    session_info = SessionInfo(
        is_logged_in=True,
        window_mode=config.behavior.window_mode,
        main_hwnd=main_hwnd,
        user_id=config.ftc.user_id,
    )
    return app, main_hwnd, session_info
