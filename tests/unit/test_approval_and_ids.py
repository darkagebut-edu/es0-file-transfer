from es0_file_transfer.core.approval import clean_approval_text, map_approval_status
from es0_file_transfer.core.ids import compute_file_id, compute_post_id


def test_approval_mapping():
    assert map_approval_status("결재 완료")[0] == "approved"
    assert map_approval_status("결재완료(사후 확인)")[0] == "approved"
    assert map_approval_status("결재 예외")[0] == "approved"
    assert map_approval_status("결재 대기")[0] == "pending"
    assert map_approval_status("반려")[0] == "rejected"
    assert map_approval_status("알 수 없는 상태")[0] == "unknown"


def test_clean_approval_html():
    raw = "<color=#4374D9> [결재 상태 :</color> <color=#4374D9>결재 예외</color><color=#4374D9>]</color>"
    cleaned = clean_approval_text(raw)
    assert "<color" not in cleaned
    assert map_approval_status(raw)[0] == "approved"


def test_ids_determinism():
    id1 = compute_post_id("Title", "2026-10-12 12:00:00", "sender")
    id2 = compute_post_id("Title", "2026-10-12 12:00:00", "sender")
    assert id1 == id2
    assert len(id1) == 12

    f_id1 = compute_file_id(id1, "file.txt", 1024)
    f_id2 = compute_file_id(id1, "file.txt", 1024)
    assert f_id1 == f_id2
    assert len(f_id1) == 12
