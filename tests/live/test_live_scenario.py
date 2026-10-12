"""
Live integration test suite for ES0-file-transfer.
Requires FTC client executable and valid credentials in config.ini.
Marked with pytest marker 'live'.
"""

from __future__ import annotations

import datetime
import hashlib
import json
from pathlib import Path

import pytest

from es0_file_transfer.cli.main import main


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


@pytest.mark.live
def test_live_end_to_end_scenario(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    title_prefix = f"pytest_라이브_{timestamp}"

    # 1. Doctor check
    ret = main(["doctor"])
    assert ret == 0
    captured = capsys.readouterr()
    doc_data = json.loads(captured.out)
    assert doc_data["ok"] is True
    assert doc_data["command"] == "doctor"

    # 2. Settings get
    ret = main(["settings", "get"])
    assert ret == 0
    captured = capsys.readouterr()
    settings_data = json.loads(captured.out)
    assert settings_data["ok"] is True

    # 3. Create test file
    send_file = tmp_path / f"test_payload_{timestamp}.txt"
    send_file.write_text(f"Live pytest payload - {timestamp}", encoding="utf-8")
    orig_sha = compute_sha256(send_file)

    # 4. Dry-run send
    ret = main(["send", str(send_file), "--title", title_prefix, "--dry-run"])
    assert ret == 0
    captured = capsys.readouterr()
    dry_send = json.loads(captured.out)
    assert dry_send["ok"] is True
    assert dry_send["meta"]["dry_run"] is True
    assert dry_send["data"]["files"][0]["sha256"] == orig_sha

    # 5. Real Send
    ret = main(["send", str(send_file), "--title", title_prefix, "--desc", "pytest 라이브 검증"])
    assert ret == 0
    captured = capsys.readouterr()
    real_send = json.loads(captured.out)
    assert real_send["ok"] is True
    assert real_send["data"]["verification"]["performed"] is True

    # 6. History check
    ret = main(["history", "--limit", "5", "--title-contains", title_prefix])
    assert ret == 0
    captured = capsys.readouterr()
    hist_data = json.loads(captured.out)
    assert hist_data["ok"] is True
    assert len(hist_data["data"]["items"]) >= 1

    # 7. Real Receive
    dest_dir = tmp_path / "received"
    ret = main(["receive", "--dest", str(dest_dir), "--max", "1", "--on-conflict", "suffix"])
    assert ret == 0
    captured = capsys.readouterr()
    recv_data = json.loads(captured.out)
    assert recv_data["ok"] is True
    assert recv_data["data"]["summary"]["downloaded"] >= 1

    dl_item = [it for it in recv_data["data"]["items"] if it["action"] == "download"][0]
    final_path = Path(dl_item["final_path"])
    assert final_path.exists()
    assert final_path.stat().st_size > 0
    assert len(compute_sha256(final_path)) == 64

    # 8. Receive with on-conflict skip
    ret = main(
        [
            "receive",
            "--dest",
            str(dest_dir),
            "--max",
            "1",
            "--on-conflict",
            "skip",
        ]
    )
    assert ret == 0
    captured = capsys.readouterr()
    skip_data = json.loads(captured.out)
    assert skip_data["ok"] is True
    assert skip_data["data"]["summary"]["skipped"] >= 1
