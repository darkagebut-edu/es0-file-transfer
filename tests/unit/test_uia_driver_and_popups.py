from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest

from es0_file_transfer.adapters.uia import driver as uia_driver_mod
from es0_file_transfer.adapters.uia import win32
from es0_file_transfer.adapters.uia.driver import UiaFtcDriver
from es0_file_transfer.core.errors import Es0Error
from es0_file_transfer.core.selection import SelectionFilter
from es0_file_transfer.infra.config import AppConfig
from es0_file_transfer.ports.driver import Attachment, InboxPost


@dataclass
class FakeRect:
    left: int = 100
    top: int = 951
    right: int = 300
    bottom: int = 976

    def height(self) -> int:
        return self.bottom - self.top

    def width(self) -> int:
        return self.right - self.left

    def mid_point(self) -> Any:
        @dataclass
        class Pt:
            x: int
            y: int

        return Pt((self.left + self.right) // 2, (self.top + self.bottom) // 2)


class FakeElement:
    def __init__(
        self,
        name: str = "",
        control_type: str = "DataItem",
        value: str = "",
        top: int = 951,
        left: int = 100,
        height: int = 25,
        children: list[FakeElement] | None = None,
        auto_id: str = "",
    ) -> None:
        self._name = name
        self._control_type = control_type
        self._value = value
        self._rect = FakeRect(left=left, top=top, right=left + 80, bottom=top + height)
        self._children = children or []
        self.clicked = 0
        self.handle = 2222

        class ElemInfo:
            pass

        self.element_info = ElemInfo()
        self.element_info.name = name
        self.element_info.control_type = control_type
        self.element_info.automation_id = auto_id
        self.element_info.rectangle = self._rect

    def exists(self, timeout: float = 0.0) -> bool:
        return True

    def window_text(self) -> str:
        return self._name

    def rectangle(self) -> FakeRect:
        return self._rect

    def legacy_properties(self) -> dict[str, Any]:
        return {"Value": self._value}

    def descendants(self) -> list[FakeElement]:
        out: list[FakeElement] = []
        for c in self._children:
            out.append(c)
            out.extend(c.descendants())
        return out

    def child_window(self, auto_id: str = "", **kwargs: Any) -> FakeElement:
        for c in self._children:
            if getattr(c.element_info, "automation_id", "") == auto_id:
                return c
        raise LookupError(f"Child window {auto_id} not found")


def _make_attachment_cells(
    row_idx: int,
    file_name: str,
    size_text: str = "15KB",
    dl_status: str = "0 / 3",
    top: int | None = None,
) -> list[FakeElement]:
    r_top = top if top is not None else 951 + row_idx * 25
    return [
        FakeElement(f"선택 row {row_idx}", "DataItem", "Unchecked", top=r_top, left=100),
        FakeElement(f"파일명 row {row_idx}", "DataItem", file_name, top=r_top, left=180),
        FakeElement(f"파일 크기 row {row_idx}", "DataItem", size_text, top=r_top, left=320),
        FakeElement(f"유효기간 row {row_idx}", "DataItem", "2026-10-30", top=r_top, left=420),
        FakeElement(f"다운로드 횟수 row {row_idx}", "DataItem", dl_status, top=r_top, left=520),
        FakeElement(f"다운로드 row {row_idx}", "DataItem", "받기", top=r_top, left=620),
    ]


def test_read_attachments_three_files_with_data_panel_collision(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cfg = AppConfig()
    driver = UiaFtcDriver(cfg)

    # Include a Custom 'Data Panel' sharing top=951 with row 0, plus 3 rows (row 2 scrolled in after wheel)
    row0_cells = _make_attachment_cells(0, "alpha.pdf", "10KB", "0 / 3", top=951)
    row1_cells = _make_attachment_cells(1, "beta.xlsx", "20KB", "1 / 3", top=976)
    row2_cells = _make_attachment_cells(2, "gamma.zip", "30KB", "0 / 3", top=976)
    data_panel = FakeElement("Data Panel", "Custom", "", top=951, left=100, height=50)

    viewport_state = {"scrolled": False}

    class FakeDetailGrid(FakeElement):
        def descendants(self) -> list[FakeElement]:
            if not viewport_state["scrolled"]:
                return [data_panel, *row0_cells, *row1_cells]
            return [data_panel, *row1_cells, *row2_cells]

    detail_grid = FakeDetailGrid(
        "gridAttachFileList", "Table", top=920, height=90, auto_id="gridAttachFileList"
    )
    main_win = FakeElement("Main", "Window", children=[detail_grid])

    monkeypatch.setattr(
        driver,
        "_scroll_grid_vertical",
        lambda dg, down=True: viewport_state.__setitem__("scrolled", True),
    )

    atts = driver._read_attachments(main_win, expected_count=3)
    assert len(atts) == 3
    assert [a.name for a in atts] == ["alpha.pdf", "beta.xlsx", "gamma.zip"]
    assert atts[1].download_count == 1
    assert atts[1].download_limit == 3


def test_download_three_attachments_on_same_post_does_not_reclick_post_or_fallback_to_row0(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cfg = AppConfig()
    driver = UiaFtcDriver(cfg)

    row0_cells = _make_attachment_cells(0, "alpha.pdf", "10KB", "0 / 3", top=951)
    row1_cells = _make_attachment_cells(1, "beta.xlsx", "20KB", "0 / 3", top=976)
    row2_cells = _make_attachment_cells(2, "gamma.zip", "30KB", "0 / 3", top=976)

    viewport_state = {"offset": 0}

    class FakeDetailGrid(FakeElement):
        def descendants(self) -> list[FakeElement]:
            if viewport_state["offset"] <= 0:
                return [*row0_cells, *row1_cells]
            return [*row1_cells, *row2_cells]

    detail_grid = FakeDetailGrid(
        "gridAttachFileList", "Table", top=920, height=90, auto_id="gridAttachFileList"
    )
    post_row = FakeElement(
        "Row 0",
        "Custom",
        children=[
            FakeElement("제목 row 0", "DataItem", "다중첨부 게시글"),
            FakeElement("보낸 날짜 row 0", "DataItem", "2026-10-22 10:00:00"),
        ],
    )
    inbox_grid = FakeElement(
        "packListGridControl", "Table", children=[post_row], auto_id="packListGridControl"
    )
    main_win = FakeElement("자료교환클라이언트", "Window", children=[inbox_grid, detail_grid])

    monkeypatch.setattr(driver, "_get_app", lambda: object())
    monkeypatch.setattr(driver, "_get_main_window", lambda: main_win)
    monkeypatch.setattr(driver, "dismiss_popups", lambda duration_sec=0.6: [])
    monkeypatch.setattr(
        uia_driver_mod,
        "click_uia_screentoclient",
        lambda hwnd, ctrl: setattr(ctrl, "clicked", ctrl.clicked + 1),
    )

    def fake_scroll(dg: Any, down: bool = True) -> None:
        viewport_state["offset"] = 1 if down else 0

    monkeypatch.setattr(driver, "_scroll_grid_vertical", fake_scroll)

    atts = [
        Attachment(name="alpha.pdf", size_text="10KB", download_count=0, download_limit=3),
        Attachment(name="beta.xlsx", size_text="20KB", download_count=0, download_limit=3),
        Attachment(name="gamma.zip", size_text="30KB", download_count=0, download_limit=3),
    ]
    post = InboxPost(
        post_id="abc123def456",
        title="다중첨부 게시글",
        sent_at="2026-10-22 10:00:00",
        attachments=atts,
    )

    for att in atts:
        driver.download(post, att)

    # Post row should only be clicked ONCE (for the 1st attachment), not re-clicked on 2nd/3rd
    assert post_row.clicked == 1
    # Each attachment's own download button (row 0, row 1, row 2) must be clicked exactly once
    assert row0_cells[-1].clicked == 1
    assert row1_cells[-1].clicked == 1
    assert row2_cells[-1].clicked == 1
    # Non-button cells must not be clicked
    assert row0_cells[1].clicked == 0
    assert row1_cells[1].clicked == 0
    assert row2_cells[1].clicked == 0


def test_download_raises_when_attachment_missing_instead_of_clicking_row0(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cfg = AppConfig()
    driver = UiaFtcDriver(cfg)
    row0_cells = _make_attachment_cells(0, "alpha.pdf", "10KB", "0 / 3", top=951)
    detail_grid = FakeElement(
        "gridAttachFileList",
        "Table",
        top=920,
        height=90,
        children=row0_cells,
        auto_id="gridAttachFileList",
    )
    inbox_grid = FakeElement("packListGridControl", "Table", auto_id="packListGridControl")
    main_win = FakeElement("Main", "Window", children=[inbox_grid, detail_grid])

    driver._selected_post_id = "abc123def456"
    monkeypatch.setattr(driver, "_get_app", lambda: object())
    monkeypatch.setattr(driver, "_get_main_window", lambda: main_win)
    monkeypatch.setattr(driver, "dismiss_popups", lambda duration_sec=0.6: [])
    monkeypatch.setattr(driver, "_scroll_grid_vertical", lambda dg, down=True: None)
    monkeypatch.setattr(
        uia_driver_mod,
        "click_uia_screentoclient",
        lambda hwnd, ctrl: setattr(ctrl, "clicked", ctrl.clicked + 1),
    )

    post = InboxPost(
        post_id="abc123def456",
        title="다중첨부 게시글",
        sent_at="2026-10-22 10:00:00",
        attachments=[],
    )
    missing_att = Attachment(
        name="nonexistent.pdf", size_text="10KB", download_count=0, download_limit=3
    )

    with pytest.raises(Es0Error) as exc_info:
        driver.download(post, missing_att)
    assert exc_info.value.code == "E_UI_NOT_FOUND"
    assert row0_cells[-1].clicked == 0


def test_list_inbox_prefilters_rows_without_clicking_unmatched_rows(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cfg = AppConfig()
    driver = UiaFtcDriver(cfg)

    def make_inbox_row(idx: int, title: str, sent_at: str, file_count: str = "1") -> FakeElement:
        return FakeElement(
            f"Row {idx}",
            "Custom",
            top=300 + idx * 25,
            children=[
                FakeElement(f"읽음 확인 row {idx}", "DataItem", "안읽음"),
                FakeElement(f"제목 row {idx}", "DataItem", title),
                FakeElement(f"보낸 사람 row {idx}", "DataItem", "홍길동"),
                FakeElement(f"보낸 날짜 row {idx}", "DataItem", sent_at),
                FakeElement(f"파일개수 row {idx}", "DataItem", file_count),
            ],
        )

    r0 = make_inbox_row(0, "무관한 문서 A", "2026-10-22 08:00:00")
    r1 = make_inbox_row(1, "기상데이터 - 2026-10-22 09:30:00", "2026-10-22 09:30:00")
    r2 = make_inbox_row(2, "무관한 문서 B", "2026-10-21 18:00:00")
    inbox_grid = FakeElement(
        "packListGridControl",
        "Table",
        children=[r0, r1, r2],
        auto_id="packListGridControl",
    )
    main_win = FakeElement("Main", "Window", children=[inbox_grid])

    monkeypatch.setattr(driver, "_switch_nav_menu", lambda name: None)
    monkeypatch.setattr(driver, "_get_main_window", lambda: main_win)
    monkeypatch.setattr(
        uia_driver_mod,
        "click_uia_screentoclient",
        lambda hwnd, ctrl: setattr(ctrl, "clicked", ctrl.clicked + 1),
    )
    monkeypatch.setattr(
        driver,
        "_read_attachments",
        lambda win, expected_count=0: [
            Attachment(name="weather.csv", size_text="12KB", download_count=0, download_limit=3)
        ],
    )

    rule = SelectionFilter(title_contains="기상데이터")
    posts = driver.list_inbox(filter_rule=rule)

    # Unmatched rows r0 and r2 must NOT be clicked! Only r1 is clicked!
    assert r0.clicked == 0
    assert r1.clicked == 1
    assert r2.clicked == 0
    matched_posts = [p for p in posts if "기상데이터" in p.title]
    assert len(matched_posts) == 1
    assert matched_posts[0].attachments[0].name == "weather.csv"


def test_handle_modal_popups_ignores_static_text_and_clicks_real_button(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    clicked_hwnds: list[int] = []
    closed_hwnds: list[int] = []

    def fake_enum_windows(cb: Any, extra: Any) -> None:
        cb(1000, extra)  # Excluded main_hwnd
        cb(5001, extra)  # WinForms completion alert popup

    def fake_get_window_text(hwnd: int) -> str:
        return {
            5001: "파일 다운로드 완료",
            5002: "파일 다운로드가 완료되었습니다. 확인을 눌러주세요.",
            5003: "확인",
        }.get(hwnd, "")

    def fake_get_class_name(hwnd: int) -> str:
        return {
            5001: "WindowsForms10.Window.8.app.0.141b42a_r9_ad1",
            5002: "WindowsForms10.STATIC.app.0.141b42a_r9_ad1",
            5003: "WindowsForms10.BUTTON.app.0.141b42a_r9_ad1",
        }.get(hwnd, "")

    def fake_enum_child_windows(hwnd: int, cb: Any, extra: Any) -> None:
        cb(5002, extra)
        cb(5003, extra)

    def fake_post_message(hwnd: int, msg: int, wparam: int, lparam: int) -> None:
        if msg == win32.win32con.BM_CLICK:
            clicked_hwnds.append(hwnd)
        elif msg == win32.win32con.WM_CLOSE:
            closed_hwnds.append(hwnd)

    monkeypatch.setattr(win32.win32gui, "EnumWindows", fake_enum_windows)
    monkeypatch.setattr(win32.win32process, "GetWindowThreadProcessId", lambda hwnd: (1, 1234))
    monkeypatch.setattr(win32.win32gui, "GetWindowText", fake_get_window_text)
    monkeypatch.setattr(win32.win32gui, "GetClassName", fake_get_class_name)
    monkeypatch.setattr(win32.win32gui, "GetWindowRect", lambda hwnd: (100, 100, 420, 260))
    monkeypatch.setattr(win32.win32gui, "GetDlgCtrlID", lambda hwnd: 1 if hwnd == 5003 else 0)
    monkeypatch.setattr(win32.win32gui, "EnumChildWindows", fake_enum_child_windows)
    monkeypatch.setattr(win32.win32gui, "PostMessage", fake_post_message)
    monkeypatch.setattr(win32, "post_click_hwnd", lambda hwnd: None)
    monkeypatch.setattr(win32.win32gui, "IsWindow", lambda hwnd: True)
    monkeypatch.setattr(win32.win32gui, "IsWindowVisible", lambda hwnd: True)

    popups = win32.handle_modal_popups(1234, exclude_hwnds={1000})
    assert len(popups) == 1
    assert "파일 다운로드 완료" in popups[0]
    assert 5002 not in clicked_hwnds
    assert 5003 in clicked_hwnds
    assert 5001 in closed_hwnds


def test_handle_modal_popups_never_closes_main_ftc_window_even_without_exclude_hwnds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    closed_hwnds: list[int] = []
    clicked_hwnds: list[int] = []

    def fake_enum_windows(cb: Any, extra: Any) -> None:
        cb(1000, extra)  # Main window with actual Win32 title and WinForms class

    monkeypatch.setattr(win32.win32gui, "EnumWindows", fake_enum_windows)
    monkeypatch.setattr(win32.win32process, "GetWindowThreadProcessId", lambda hwnd: (1, 1234))
    monkeypatch.setattr(
        win32.win32gui,
        "GetWindowText",
        lambda hwnd: "홍길동 님의 인터넷망 자료전송" if hwnd == 1000 else "",
    )
    monkeypatch.setattr(
        win32.win32gui,
        "GetClassName",
        lambda hwnd: "WindowsForms10.Window.8.app.0.bf7771_r8_ad1",
    )
    monkeypatch.setattr(win32.win32gui, "GetWindowRect", lambda hwnd: (0, 0, 500, 400))
    monkeypatch.setattr(
        win32.win32gui,
        "PostMessage",
        lambda hwnd, msg, wp, lp: (
            closed_hwnds.append(hwnd)
            if msg == win32.win32con.WM_CLOSE
            else clicked_hwnds.append(hwnd)
        ),
    )
    monkeypatch.setattr(win32.win32gui, "IsWindow", lambda hwnd: True)
    monkeypatch.setattr(win32.win32gui, "IsWindowVisible", lambda hwnd: True)
    monkeypatch.setattr(win32.win32gui, "IsIconic", lambda hwnd: False)

    popups = win32.handle_modal_popups(1234)
    assert popups == []
    assert 1000 not in closed_hwnds
    assert 1000 not in clicked_hwnds


def test_handle_modal_popups_does_not_abort_in_progress_download_popup_with_cancel_button(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    clicked_hwnds: list[int] = []
    closed_hwnds: list[int] = []
    state = {"btn_text": "취소", "label_text": "sample1.txt 다운로드 중..."}

    def fake_enum_windows(cb: Any, extra: Any) -> None:
        cb(6001, extra)

    def fake_get_window_text(hwnd: int) -> str:
        return {
            6001: "파일 다운로드",
            6002: str(state["label_text"]),
            6003: str(state["btn_text"]),
        }.get(hwnd, "")

    def fake_get_class_name(hwnd: int) -> str:
        return {
            6001: "WindowsForms10.Window.8.app.0.bf7771_r8_ad1",
            6002: "WindowsForms10.Window.8.app.0.bf7771_r8_ad1",
            6003: "WindowsForms10.BUTTON.app.0.bf7771_r8_ad1",
        }.get(hwnd, "")

    def fake_enum_child_windows(hwnd: int, cb: Any, extra: Any) -> None:
        cb(6002, extra)
        cb(6003, extra)

    def fake_post_message(hwnd: int, msg: int, wparam: int, lparam: int) -> None:
        if msg == win32.win32con.BM_CLICK:
            clicked_hwnds.append(hwnd)
        elif msg == win32.win32con.WM_CLOSE:
            closed_hwnds.append(hwnd)

    monkeypatch.setattr(win32.win32gui, "EnumWindows", fake_enum_windows)
    monkeypatch.setattr(win32.win32process, "GetWindowThreadProcessId", lambda hwnd: (1, 1234))
    monkeypatch.setattr(win32.win32gui, "GetWindowText", fake_get_window_text)
    monkeypatch.setattr(win32.win32gui, "GetClassName", fake_get_class_name)
    monkeypatch.setattr(win32.win32gui, "GetWindowRect", lambda hwnd: (100, 100, 420, 260))
    monkeypatch.setattr(win32.win32gui, "GetDlgCtrlID", lambda hwnd: 0)
    monkeypatch.setattr(win32.win32gui, "EnumChildWindows", fake_enum_child_windows)
    monkeypatch.setattr(win32.win32gui, "PostMessage", fake_post_message)
    monkeypatch.setattr(win32, "post_click_hwnd", lambda hwnd: None)
    monkeypatch.setattr(win32.win32gui, "IsWindow", lambda hwnd: True)
    monkeypatch.setattr(win32.win32gui, "IsWindowVisible", lambda hwnd: True)
    monkeypatch.setattr(win32.win32gui, "IsIconic", lambda hwnd: False)
    monkeypatch.setattr(win32.win32gui, "IsWindowEnabled", lambda hwnd: True)

    # While downloading (button is '취소'), must NOT click Cancel or close FrmDownload
    popups_in_progress = win32.handle_modal_popups(1234, exclude_hwnds={1000})
    assert popups_in_progress == []
    assert clicked_hwnds == []
    assert closed_hwnds == []

    # Once download completes (setBtnText('닫기')), must click '닫기' and close FrmDownload
    state["btn_text"] = "닫기"
    state["label_text"] = "파일 다운로드 완료"
    popups_done = win32.handle_modal_popups(1234, exclude_hwnds={1000})
    assert len(popups_done) == 1
    assert 6003 in clicked_hwnds
    assert 6001 in closed_hwnds


def test_handle_modal_popups_skips_winforms_label_containing_ye_or_hwakin(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    clicked_hwnds: list[int] = []

    def fake_enum_windows(cb: Any, extra: Any) -> None:
        cb(7001, extra)

    def fake_get_window_text(hwnd: int) -> str:
        return {
            7001: "전송 확인",
            7002: "결재예외 확인",  # Non-STATIC WinForms LabelControl containing '예' and '확인'
            7003: "확인(&O)",  # Real button
        }.get(hwnd, "")

    def fake_get_class_name(hwnd: int) -> str:
        return {
            7001: "WindowsForms10.Window.8.app.0.bf7771_r8_ad1",
            7002: "WindowsForms10.Window.8.app.0.bf7771_r8_ad1",
            7003: "WindowsForms10.BUTTON.app.0.bf7771_r8_ad1",
        }.get(hwnd, "")

    def fake_enum_child_windows(hwnd: int, cb: Any, extra: Any) -> None:
        cb(7002, extra)
        cb(7003, extra)

    def fake_post_message(hwnd: int, msg: int, wparam: int, lparam: int) -> None:
        if msg == win32.win32con.BM_CLICK:
            clicked_hwnds.append(hwnd)

    monkeypatch.setattr(win32.win32gui, "EnumWindows", fake_enum_windows)
    monkeypatch.setattr(win32.win32process, "GetWindowThreadProcessId", lambda hwnd: (1, 1234))
    monkeypatch.setattr(win32.win32gui, "GetWindowText", fake_get_window_text)
    monkeypatch.setattr(win32.win32gui, "GetClassName", fake_get_class_name)
    monkeypatch.setattr(win32.win32gui, "GetWindowRect", lambda hwnd: (100, 100, 420, 260))
    monkeypatch.setattr(win32.win32gui, "GetDlgCtrlID", lambda hwnd: 0)
    monkeypatch.setattr(win32.win32gui, "EnumChildWindows", fake_enum_child_windows)
    monkeypatch.setattr(win32.win32gui, "PostMessage", fake_post_message)
    monkeypatch.setattr(win32, "post_click_hwnd", lambda hwnd: None)
    monkeypatch.setattr(win32.win32gui, "IsWindow", lambda hwnd: True)
    monkeypatch.setattr(win32.win32gui, "IsWindowVisible", lambda hwnd: True)
    monkeypatch.setattr(win32.win32gui, "IsIconic", lambda hwnd: False)
    monkeypatch.setattr(win32.win32gui, "IsWindowEnabled", lambda hwnd: True)

    win32.handle_modal_popups(1234, exclude_hwnds={1000})
    assert 7002 not in clicked_hwnds
    assert 7003 in clicked_hwnds


def test_profiles_internet_and_intranet_schema_and_regex() -> None:
    import dataclasses
    import re

    from es0_file_transfer.adapters.uia.profiles import get_profile

    inet = get_profile("internet")
    intra = get_profile("intranet")

    assert inet.name == "internet"
    assert intra.name == "intranet"
    assert inet.desc_required is False
    assert intra.desc_required is True

    assert re.search(inet.login_title_re, "인터넷망 로그인")
    assert re.search(inet.main_title_re, "홍길동 님의 인터넷망 자료전송")
    assert re.search(intra.login_title_re, "업무망 로그인")
    assert re.search(intra.login_title_re, "망간 자료전송 로그인")
    assert re.search(intra.main_title_re, "홍길동 님의 업무망 자료전송")

    assert intra.inbox_grid_auto_id == "packListGridControl"
    assert intra.attachment_grid_auto_id == "gridAttachFileList"
    assert intra.detail_panel_auto_id == "UcPackFileInfo"
    assert intra.attachment_count_label_auto_id == "labelAttatchFile"
    assert intra.settings_save_btn_auto_id == "save"
    assert intra.settings_cancel_btn_auto_id == "cancel"

    # Even if a custom profile sets generic WindowsForms10.* class names,
    # win32._get_window_classes must ignore generic WinForms classes so popups aren't skipped
    custom_intra = dataclasses.replace(
        intra,
        main_window_class="WindowsForms10.Window.8.app.0.bf7771_r8_ad1",
        login_window_class="WindowsForms10.Window.8.app.0.bf7771_r8_ad1",
        send_popup_class="WindowsForms10.Window.8.app.0.bf7771_r8_ad1",
        modify_popup_class="WindowsForms10.Window.8.app.0.bf7771_r8_ad1",
    )
    skip_classes = win32._get_window_classes(custom_intra)
    assert all(not c.startswith("WindowsForms10.") for c in skip_classes)


def test_extract_post_row_summary_supports_both_internet_and_intranet_columns() -> None:
    cfg = AppConfig()
    driver = UiaFtcDriver(cfg)

    intranet_row = FakeElement(
        "Row 1",
        "Custom",
        children=[
            FakeElement("선택 row 0", "DataItem", "Unchecked"),
            FakeElement("제목 row 0", "DataItem", "[반출] 답변지 - 2026-10-23 17:39:56"),
            FakeElement("보낸사람 row 0", "DataItem", "홍길동"),
            FakeElement("수신일자 row 0", "DataItem", "2026-10-23 17:40:20"),
            FakeElement("첨부 row 0", "DataItem", "2"),
        ],
    )
    title, sender, sent_at, file_count = driver._extract_post_row_summary(intranet_row)
    assert title == "[반출] 답변지 - 2026-10-23 17:39:56"
    assert sender == "홍길동"
    assert sent_at == "2026-10-23 17:40:20"
    assert file_count == 2


def test_download_reselects_correct_row_when_post_title_contains_date(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cfg = AppConfig()
    driver = UiaFtcDriver(cfg)

    row0_post = FakeElement(
        "Row 1",
        "Custom",
        top=300,
        children=[
            FakeElement("제목 row 0", "DataItem", "[반출] 답변지 - 2026-10-23 17:39:56"),
            FakeElement("보낸 날짜 row 0", "DataItem", "2026-10-23"),
        ],
    )
    row1_other = FakeElement(
        "Row 2",
        "Custom",
        top=325,
        children=[
            FakeElement("제목 row 1", "DataItem", "다른 게시글"),
            FakeElement("보낸 날짜 row 1", "DataItem", "2026-10-23"),
        ],
    )
    row0_att_cells = _make_attachment_cells(0, "ANSWERS.md", "10KB", "0 / 3", top=951)
    detail_grid = FakeElement(
        "gridAttachFileList",
        "Table",
        top=920,
        height=90,
        children=row0_att_cells,
        auto_id="gridAttachFileList",
    )
    inbox_grid = FakeElement(
        "packListGridControl",
        "Table",
        children=[row0_post, row1_other],
        auto_id="packListGridControl",
    )
    main_win = FakeElement("Main", "Window", children=[inbox_grid, detail_grid])

    # Simulate another post being selected at the end of list_inbox
    driver._selected_post_id = "other_post_id"
    monkeypatch.setattr(driver, "_get_app", lambda: object())
    monkeypatch.setattr(driver, "_get_main_window", lambda: main_win)
    monkeypatch.setattr(driver, "dismiss_popups", lambda duration_sec=0.6: [])
    monkeypatch.setattr(
        uia_driver_mod,
        "click_uia_screentoclient",
        lambda hwnd, ctrl: setattr(ctrl, "clicked", ctrl.clicked + 1),
    )

    att = Attachment(name="ANSWERS.md", size_text="10KB", download_count=0, download_limit=3)
    post = InboxPost(
        post_id="f18ce259783c",
        title="[반출] 답변지 - 2026-10-23 17:39:56",
        sent_at="2026-10-23 17:40:20",
        attachments=[att],
    )

    driver.download(post, att)
    assert row0_post.clicked == 1
    assert row1_other.clicked == 0
    assert row0_att_cells[-1].clicked == 1
