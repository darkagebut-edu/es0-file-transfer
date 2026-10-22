import json

import pytest

from es0_file_transfer.adapters.fake.driver import FakeFtcDriver
from es0_file_transfer.cli.main import main
from es0_file_transfer.ports.driver import Attachment, FtcSettings, InboxPost, SentPost


@pytest.fixture
def fake_driver(tmp_path):
    download_dir = tmp_path / "downloads"
    download_dir.mkdir(parents=True, exist_ok=True)
    return FakeFtcDriver(
        inbox_posts=[
            InboxPost(
                post_id="p01",
                title="망간전송 자동화 - 2026-10-12 12:00:00",
                sent_at="2026-10-12 12:00:00",
                attachments=[
                    Attachment(
                        name="report.pdf", size_text="10KB", download_count=0, download_limit=3
                    ),
                ],
            )
        ],
        sent_posts=[
            SentPost(
                post_id="s01",
                title="망간전송 자동화 - 2026-10-12 12:00:00",
                sent_at="2026-10-12 12:00:00",
                approval_state="결재 예외",
                status="approved",
                file_count=1,
            )
        ],
        settings=FtcSettings(download_dir=download_dir, session_timeout_min=999),
    )


def test_schema_command(capsys):
    ret = main(["schema"])
    assert ret == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    data = json.loads(captured.out)
    assert data["ok"] is True
    assert "commands" in data["data"]


def test_version_command(capsys):
    ret = main(["version"])
    assert ret == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    data = json.loads(captured.out)
    assert data["ok"] is True
    assert "version" in data["data"]


def test_send_dry_run(tmp_path, fake_driver, capsys):
    f = tmp_path / "file.txt"
    f.write_text("content")

    ret = main(["send", str(f), "--dry-run"], driver=fake_driver)
    assert ret == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    out_json = json.loads(captured.out)
    assert out_json["ok"] is True
    assert out_json["data"]["count"] == 1
    # Check that driver send_to_me was NOT called
    assert not any(call[0] == "send_to_me" for call in fake_driver.calls)


def test_send_real_with_fake_driver(tmp_path, fake_driver, capsys):
    f = tmp_path / "file.txt"
    f.write_text("content")

    ret = main(["send", str(f), "--no-verify"], driver=fake_driver)
    assert ret == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    out_json = json.loads(captured.out)
    assert out_json["ok"] is True
    # Driver send_to_me called
    assert any(call[0] == "send_to_me" for call in fake_driver.calls)


def test_receive_dry_run(tmp_path, fake_driver, capsys):
    dest = tmp_path / "dest"
    ret = main(["receive", "--dest", str(dest), "--dry-run"], driver=fake_driver)
    assert ret == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    out_json = json.loads(captured.out)
    assert out_json["ok"] is True
    assert out_json["data"]["summary"]["downloaded"] == 1
    # Check that download was NOT called in dry-run
    assert not any(call[0] == "download" for call in fake_driver.calls)


def test_receive_dry_run_without_dest(fake_driver, capsys):
    ret = main(["receive", "--dry-run"], driver=fake_driver)
    assert ret == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    out_json = json.loads(captured.out)
    assert out_json["ok"] is True
    assert out_json["data"]["dest"] == str(fake_driver.get_settings().download_dir.resolve())
    assert out_json["data"]["source_dir"] == str(fake_driver.get_settings().download_dir)
    assert out_json["data"]["summary"]["downloaded"] == 1


def test_receive_real_skip_relocate_when_dest_omitted(tmp_path, fake_driver, capsys, monkeypatch):
    download_dir = fake_driver.get_settings().download_dir

    orig_download = fake_driver.download

    def mock_download(post, attachment):
        orig_download(post, attachment)
        f = download_dir / attachment.name
        f.write_text("sample content", encoding="utf-8")

    monkeypatch.setattr(fake_driver, "download", mock_download)

    ret = main(["receive"], driver=fake_driver)
    assert ret == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    out_json = json.loads(captured.out)
    assert out_json["ok"] is True
    assert out_json["data"]["summary"]["downloaded"] == 1
    dl_item = out_json["data"]["items"][0]
    assert dl_item["status"] == "ok"
    expected_path = download_dir / "report.pdf"
    assert dl_item["final_path"] == str(expected_path)
    assert expected_path.exists()
    assert not (download_dir / "report (1).pdf").exists()


def test_receive_real_skip_relocate_when_dest_matches_download_dir(
    tmp_path, fake_driver, capsys, monkeypatch
):
    download_dir = fake_driver.get_settings().download_dir

    orig_download = fake_driver.download

    def mock_download(post, attachment):
        orig_download(post, attachment)
        f = download_dir / attachment.name
        f.write_text("sample content", encoding="utf-8")

    monkeypatch.setattr(fake_driver, "download", mock_download)

    ret = main(["receive", "--dest", str(download_dir)], driver=fake_driver)
    assert ret == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    out_json = json.loads(captured.out)
    assert out_json["ok"] is True
    assert out_json["data"]["summary"]["downloaded"] == 1
    dl_item = out_json["data"]["items"][0]
    assert dl_item["status"] == "ok"
    expected_path = download_dir / "report.pdf"
    assert dl_item["final_path"] == str(expected_path)
    assert expected_path.exists()
    assert not (download_dir / "report (1).pdf").exists()


def test_receive_real_relocates_when_dest_is_different(tmp_path, fake_driver, capsys, monkeypatch):
    download_dir = fake_driver.get_settings().download_dir
    dest_dir = tmp_path / "custom_dest"

    orig_download = fake_driver.download

    def mock_download(post, attachment):
        orig_download(post, attachment)
        f = download_dir / attachment.name
        f.write_text("sample content", encoding="utf-8")

    monkeypatch.setattr(fake_driver, "download", mock_download)

    ret = main(["receive", "--dest", str(dest_dir)], driver=fake_driver)
    assert ret == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    out_json = json.loads(captured.out)
    assert out_json["ok"] is True
    assert out_json["data"]["summary"]["downloaded"] == 1
    dl_item = out_json["data"]["items"][0]
    assert dl_item["status"] == "ok"
    expected_path = dest_dir / "report.pdf"
    assert dl_item["final_path"] == str(expected_path)
    assert expected_path.exists()
    assert not (download_dir / "report.pdf").exists()


def test_receive_dest_file_fails_with_e_input(tmp_path, fake_driver, capsys):
    existing_file = tmp_path / "already_a_file.txt"
    existing_file.write_text("not a dir", encoding="utf-8")
    ret = main(["receive", "--dest", str(existing_file)], driver=fake_driver)
    assert ret == 2
    captured = capsys.readouterr()
    data = json.loads(captured.err)
    assert data["ok"] is False
    assert data["error"]["code"] == "E_INPUT"
    assert "must be a directory" in data["error"]["message"]


def test_receive_dest_dot_relative_path_when_in_download_dir(
    tmp_path, fake_driver, capsys, monkeypatch
):
    download_dir = fake_driver.get_settings().download_dir
    orig_download = fake_driver.download

    def mock_download(post, attachment):
        orig_download(post, attachment)
        f = download_dir / attachment.name
        f.write_text("sample content", encoding="utf-8")

    monkeypatch.setattr(fake_driver, "download", mock_download)
    monkeypatch.chdir(download_dir)

    ret = main(["receive", "--dest", "."], driver=fake_driver)
    assert ret == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    out_json = json.loads(captured.out)
    assert out_json["ok"] is True
    assert out_json["data"]["summary"]["downloaded"] == 1
    dl_item = out_json["data"]["items"][0]
    assert dl_item["status"] == "ok"
    expected_path = download_dir / "report.pdf"
    assert dl_item["final_path"] == str(expected_path)
    assert expected_path.exists()
    assert not (download_dir / "report (1).pdf").exists()


def test_receive_conflict_skip_when_dest_omitted_and_file_exists(tmp_path, fake_driver, capsys):
    download_dir = fake_driver.get_settings().download_dir
    existing = download_dir / "report.pdf"
    existing.write_text("old content", encoding="utf-8")

    ret = main(["receive", "--on-conflict", "skip"], driver=fake_driver)
    assert ret == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    out_json = json.loads(captured.out)
    assert out_json["ok"] is True
    assert out_json["data"]["summary"]["downloaded"] == 0
    assert out_json["data"]["summary"]["skipped"] == 1
    item = out_json["data"]["items"][0]
    assert item["action"] == "skip"
    assert item["reason"] == "conflict_skip"
    assert existing.read_text(encoding="utf-8") == "old content"
    assert not any(call[0] == "download" for call in fake_driver.calls)


def test_receive_conflict_suffix_when_dest_omitted_and_file_already_in_download_dir(
    tmp_path, fake_driver, capsys, monkeypatch
):
    download_dir = fake_driver.get_settings().download_dir
    existing = download_dir / "report.pdf"
    existing.write_text("old content", encoding="utf-8")

    orig_download = fake_driver.download

    def mock_download(post, attachment):
        orig_download(post, attachment)
        # FTC client detects collision in download_dir and saves as report (1).pdf
        f = download_dir / "report (1).pdf"
        f.write_text("new content", encoding="utf-8")

    monkeypatch.setattr(fake_driver, "download", mock_download)

    ret = main(["receive", "--on-conflict", "suffix"], driver=fake_driver)
    assert ret == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    out_json = json.loads(captured.out)
    assert out_json["ok"] is True
    assert out_json["data"]["summary"]["downloaded"] == 1
    dl_item = out_json["data"]["items"][0]
    assert dl_item["status"] == "ok"
    expected_path = download_dir / "report (1).pdf"
    assert dl_item["final_path"] == str(expected_path)
    assert expected_path.exists()
    assert existing.read_text(encoding="utf-8") == "old content"
    assert not (download_dir / "report (1) (1).pdf").exists()


def test_clipboard_dry_run(fake_driver, capsys):
    ret = main(["clipboard", "--text", "Sample clipboard", "--dry-run"], driver=fake_driver)
    assert ret == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    out_json = json.loads(captured.out)
    assert out_json["ok"] is True
    assert out_json["data"]["length"] == 16
    assert not any(call[0] == "send_clipboard" for call in fake_driver.calls)


def test_settings_get(fake_driver, capsys):
    ret = main(["settings", "get"], driver=fake_driver)
    assert ret == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    out_json = json.loads(captured.out)
    assert out_json["ok"] is True
    assert out_json["data"]["session_timeout_min"] == 999


def test_settings_set_dry_run(fake_driver, capsys):
    ret = main(["settings", "set", "--session-timeout", "600", "--dry-run"], driver=fake_driver)
    assert ret == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    out_json = json.loads(captured.out)
    assert out_json["ok"] is True
    assert out_json["data"]["after"]["session_timeout_min"] == 600
    assert not any(call[0] == "set_settings" for call in fake_driver.calls)


def test_history(fake_driver, capsys):
    ret = main(["history", "--limit", "5"], driver=fake_driver)
    assert ret == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    out_json = json.loads(captured.out)
    assert out_json["ok"] is True
    assert len(out_json["data"]["items"]) == 1


def test_input_error_exit_code(capsys):
    ret = main(["invalid_command_xyz"])
    assert ret == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    err_json = json.loads(captured.err)
    assert err_json["ok"] is False
    assert err_json["error"]["code"] == "E_INPUT"


def test_receive_multi_attachments_downloads_all_three_and_skips_get_settings(
    tmp_path, capsys, monkeypatch
):
    download_dir = tmp_path / "downloads"
    download_dir.mkdir(parents=True, exist_ok=True)
    driver = FakeFtcDriver(
        inbox_posts=[
            InboxPost(
                post_id="p_multi",
                title="다중 첨부 테스트 - 2026-10-22 10:00:00",
                sent_at="2026-10-22 10:00:00",
                attachments=[
                    Attachment(
                        name="first.pdf", size_text="10KB", download_count=0, download_limit=3
                    ),
                    Attachment(
                        name="second.xlsx", size_text="20KB", download_count=0, download_limit=3
                    ),
                    Attachment(
                        name="third.zip", size_text="30KB", download_count=0, download_limit=3
                    ),
                ],
            )
        ],
        settings=FtcSettings(download_dir=download_dir, session_timeout_min=999),
    )

    orig_download = driver.download

    def mock_download(post, attachment):
        orig_download(post, attachment)
        f = download_dir / attachment.name
        f.write_text(f"content of {attachment.name}", encoding="utf-8")

    monkeypatch.setattr(driver, "download", mock_download)

    ret = main(["receive"], driver=driver)
    assert ret == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    out_json = json.loads(captured.out)
    assert out_json["ok"] is True
    assert out_json["data"]["summary"]["candidates"] == 3
    assert out_json["data"]["summary"]["downloaded"] == 3
    assert out_json["data"]["summary"]["failed"] == 0

    downloaded_names = [item["file_name"] for item in out_json["data"]["items"]]
    assert downloaded_names == ["first.pdf", "second.xlsx", "third.zip"]
    for name in downloaded_names:
        assert (download_dir / name).exists()

    call_names = [c[0] for c in driver.calls]
    assert "get_settings" not in call_names
    assert "get_download_dir" in call_names
    assert call_names.count("download") == 3
    assert "dismiss_popups" in call_names
    assert "cleanup" in call_names
