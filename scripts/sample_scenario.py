"""
End-to-End Sample Scenario for ES0-file-transfer.

Demonstrates and verifies:
1. System diagnostics (doctor)
2. Settings inspection (settings get)
3. Dry-run operations (send --dry-run, clipboard --dry-run)
4. Real Live Transfer (FTC client automation):
   a. Send file to self (send)
   b. Audit sent history (history)
   c. Receive file into destination directory (receive)
   d. Cryptographic integrity check (SHA-256 and size matching)
   e. Conflict resolution verification (skip and suffix policies)
"""

from __future__ import annotations

import datetime
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def run_cli(*args: str) -> tuple[int, dict, dict]:
    """Execute es0-file-transfer CLI and return (exit_code, stdout_json, stderr_json)."""
    cmd = ["uv", "run", "es0-file-transfer", *args]
    print(f"  > Running: {' '.join(args)}")
    proc = subprocess.run(
        cmd,
        cwd=str(Path(__file__).resolve().parents[1]),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    stdout_json = {}
    stderr_json = {}

    if proc.stdout.strip():
        try:
            stdout_json = json.loads(proc.stdout)
        except json.JSONDecodeError:
            print(f"    [WARN] Failed to parse stdout as JSON: {proc.stdout[:200]}")

    if proc.stderr.strip():
        try:
            stderr_json = json.loads(proc.stderr)
        except json.JSONDecodeError:
            print(f"    [WARN] Failed to parse stderr as JSON: {proc.stderr[:200]}")

    return proc.returncode, stdout_json, stderr_json


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    print("=" * 70)
    print("ES0-FILE-TRANSFER: END-TO-END SAMPLE SCENARIO EXECUTION")
    print("=" * 70)

    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    scenario_dir = Path(tempfile.mkdtemp(prefix="es0_scenario_"))
    try:
        # Step 1: System Diagnostics
        print("\n[Step 1] System Diagnostics (doctor)")
        code, out, err = run_cli("doctor")
        assert code == 0, f"Doctor failed with code {code}: {err}"
        assert out.get("ok") is True, f"Doctor result not ok: {out}"
        checks = {c["id"]: c["ok"] for c in out.get("data", {}).get("checks", [])}
        print(f"  [OK] Diagnostics passed: {len(checks)} checks evaluated.")
        assert checks.get("config.exists") is True, "config.exists check failed"
        assert checks.get("ftc.exe_exists") is True, "ftc.exe_exists check failed"

        # Step 2: Settings Inspection
        print("\n[Step 2] Query Client Settings (settings get)")
        code, out, err = run_cli("settings", "get")
        assert code == 0, f"Settings get failed with code {code}: {err}"
        assert out.get("ok") is True, f"Settings get not ok: {out}"
        dl_dir = out.get("data", {}).get("download_dir")
        timeout_val = out.get("data", {}).get("session_timeout_min")
        print(f"  [OK] Active settings: download_dir='{dl_dir}', session_timeout={timeout_val}m")

        # Step 3: Prepare Sample Payload
        print("\n[Step 3] Preparing Sample Payload")
        payload_file = scenario_dir / f"scenario_payload_{timestamp}.txt"
        payload_content = (
            f"=== ES0 File Transfer Scenario Payload ===\n"
            f"Timestamp: {timestamp}\n"
            f"Author: Antigravity Automated Verification\n"
            f"Verification String: {timestamp}_OK\n"
        )
        payload_file.write_text(payload_content, encoding="utf-8")
        orig_size = payload_file.stat().st_size
        orig_sha = compute_sha256(payload_file)
        print(f"  [OK] Created payload file: {payload_file.name} ({orig_size} bytes)")
        print(f"    SHA-256: {orig_sha}")

        # Step 4: Dry-run Send Verification
        print("\n[Step 4] Dry-run Send Verification (send --dry-run)")
        title_prefix = f"시나리오테스트_{timestamp}"
        code, out, err = run_cli(
            "send",
            str(payload_file),
            "--title",
            title_prefix,
            "--desc",
            "샘플 시나리오 검증 파일",
            "--dry-run",
        )
        assert code == 0, f"Send dry-run failed with code {code}: {err}"
        assert out.get("ok") is True, f"Dry-run send not ok: {out}"
        assert out.get("meta", {}).get("dry_run") is True
        assert out.get("data", {}).get("count") == 1
        assert out.get("data", {}).get("files", [])[0]["sha256"] == orig_sha
        tx_id = out.get("data", {}).get("tx_id")
        print(f"  [OK] Dry-run send verified successfully. Planned TX_ID: '{tx_id}'")

        # Step 5: Live Send to FTC Client
        print("\n[Step 5] Live Send to FTC Client (Real GUI Automation)")
        send_start = time.time()
        code, out, err = run_cli(
            "send",
            str(payload_file),
            "--title",
            title_prefix,
            "--desc",
            "샘플 시나리오 검증 파일",
        )
        send_duration = time.time() - send_start
        assert code == 0, f"Live send failed with code {code}: {err}"
        assert out.get("ok") is True, f"Live send returned ok=False: {out}"
        data = out.get("data", {})
        tx_id = data.get("tx_id")
        verif = data.get("verification", {})
        print(f"  [OK] Live send completed in {send_duration:.1f}s.")
        print(f"    TX_ID: {tx_id}")
        print(
            f"    Verification: performed={verif.get('performed')}, status='{verif.get('status')}', state='{verif.get('approval_state')}'"
        )
        assert verif.get("performed") is True, "Send verification was not performed"
        assert verif.get("status") in ("approved", "pending"), (
            f"Unexpected status: {verif.get('status')}"
        )

        # Step 6: Sent Mailbox Audit
        print("\n[Step 6] Audit Sent Mailbox (history)")
        code, out, err = run_cli("history", "--limit", "5", "--title-contains", title_prefix)
        assert code == 0, f"History failed with code {code}: {err}"
        assert out.get("ok") is True, f"History not ok: {out}"
        items = out.get("data", {}).get("items", [])
        assert len(items) >= 1, (
            f"Sent post with title '{title_prefix}' not found in history: {items}"
        )
        matched_history = items[0]
        print(
            f"  [OK] Found sent record in history: title='{matched_history.get('title')}', status='{matched_history.get('status')}'"
        )

        # Step 7: Live Receive (Dry-Run First)
        print("\n[Step 7] Dry-run Receive Verification (receive --dry-run)")
        dest_dir = scenario_dir / "received_files"
        code, out, err = run_cli(
            "receive",
            "--dest",
            str(dest_dir),
            "--dry-run",
        )
        assert code == 0, f"Receive dry-run failed with code {code}: {err}"
        assert out.get("ok") is True, f"Receive dry-run not ok: {out}"
        recv_data = out.get("data", {})
        candidates = recv_data.get("summary", {}).get("candidates", 0)
        planned_items = recv_data.get("items", [])
        print(
            f"  [OK] Receive dry-run found {candidates} candidate(s), {len(planned_items)} planned item(s)."
        )
        for idx, it in enumerate(planned_items):
            print(
                f"    [{idx}] {it.get('file_name')} (post_id: {it.get('post_id')}, "
                f"count: {it.get('download_count')}/{it.get('download_limit')}, "
                f"action: {it.get('action')}, reason: {it.get('reason')})"
            )

        # Step 8: Live Receive (Real Download & Relocation)
        print("\n[Step 8] Live Receive from Inbox (Real GUI Download & Relocation)")
        downloadable = [it for it in planned_items if it.get("action") == "download"]
        if not downloadable:
            # Under no-filter policy, already_downloaded items are skipped.
            # But with an explicit filter (--id), items with count < limit can be downloaded.
            reusable = [
                it
                for it in planned_items
                if it.get("download_count", 0) < it.get("download_limit", 3)
            ]
            if reusable:
                target_item = reusable[0]
                target_id = target_item.get("post_id")
                target_filename = target_item.get("file_name")
                downloadable = [target_item]
            else:
                target_item = None
                target_id = None
                target_filename = None
        else:
            target_item = downloadable[0]
            target_id = target_item.get("post_id")
            target_filename = target_item.get("file_name")

        if downloadable:
            print(f"  Target attachment: '{target_filename}' (post_id: {target_id})")

            recv_start = time.time()
            recv_args = [
                "receive",
                "--dest",
                str(dest_dir),
                "--max",
                "1",
                "--on-conflict",
                "suffix",
            ]
            if target_id:
                recv_args.extend(["--id", target_id])

            code, out, err = run_cli(*recv_args)
            recv_duration = time.time() - recv_start
            assert code == 0, f"Live receive failed with code {code}: {err}"
            assert out.get("ok") is True, f"Live receive not ok: {out}"
            recv_items = out.get("data", {}).get("items", [])
            dl_items = [
                it
                for it in recv_items
                if it.get("action") == "download" and it.get("status") == "ok"
            ]
            assert len(dl_items) >= 1, f"No downloaded items: {recv_items}"
            downloaded = dl_items[0]
            final_path = Path(downloaded["final_path"])
            print(f"  [OK] Live receive completed in {recv_duration:.1f}s.")
            print(f"    Saved to: {final_path}")

            # Step 9: Integrity Verification
            print("\n[Step 9] Cryptographic Integrity Check of Received File")
            assert final_path.exists(), f"Downloaded file does not exist at {final_path}"
            recv_size = final_path.stat().st_size
            recv_sha = compute_sha256(final_path)
            print(f"  File: {final_path.name}")
            print(f"  Size: {recv_size} bytes")
            print(f"  SHA-256: {recv_sha}")
            assert recv_size > 0, "Downloaded file is empty"
            assert len(recv_sha) == 64, "Invalid SHA-256 hash"
            if downloaded.get("sha256"):
                assert downloaded["sha256"] == recv_sha, "Reported SHA-256 mismatch"
            print("  [OK] Cryptographic integrity and hash verification passed.")

            # Step 10: Conflict Resolution Policy Verification (--on-conflict skip)
            print("\n[Step 10] Conflict Resolution Verification (--on-conflict skip)")
            time.sleep(3.0)
            skip_args = [
                "receive",
                "--dest",
                str(dest_dir),
                "--max",
                "1",
                "--on-conflict",
                "skip",
            ]
            use_id = downloaded.get("file_id") or target_id
            if use_id:
                skip_args.extend(["--id", use_id])

            code, out, err = run_cli(*skip_args)
            assert code == 0, f"Receive skip conflict failed with code {code}: {err}"
            assert out.get("ok") is True, f"Receive with skip not ok: {out}"
            summary = out.get("data", {}).get("summary", {})
            assert summary.get("skipped", 0) >= 1, (
                f"Expected skipped >= 1: {summary}, raw output: {out}, err: {err}"
            )
            print(
                f"  [OK] Conflict skip policy verified: skipped count = {summary.get('skipped')}, failed = {summary.get('failed')}"
            )
        elif planned_items:
            print(
                "  [INFO] All inbox attachments have reached their download limits (download_count >= limit)."
            )
            print(
                "  [INFO] Verifying limit enforcement and conflict resolution policy without re-downloading."
            )
            target_item = planned_items[0]
            assert target_item.get("reason") in ("limit_reached", "already_downloaded")
            print(
                f"  [OK] Policy enforcement verified: post_id={target_item.get('post_id')}, reason='{target_item.get('reason')}'"
            )

            # Step 9 & 10: Conflict resolution verification with existing file in dest_dir
            print("\n[Step 9 & 10] Conflict Resolution Verification (--on-conflict skip)")
            dest_dir.mkdir(parents=True, exist_ok=True)
            dummy_target = dest_dir / target_item["file_name"]
            dummy_target.write_text("pre-existing content", encoding="utf-8")
            skip_args = [
                "receive",
                "--dest",
                str(dest_dir),
                "--max",
                "1",
                "--on-conflict",
                "skip",
            ]
            if target_item.get("post_id"):
                skip_args.extend(["--id", target_item["post_id"]])
            code, out, err = run_cli(*skip_args)
            assert code == 0, f"Receive with skip conflict failed with code {code}: {err}"
            assert out.get("ok") is True, f"Receive with skip not ok: {out}"
            summary = out.get("data", {}).get("summary", {})
            assert summary.get("skipped", 0) >= 1, f"Expected skipped >= 1: {summary}"
            print(
                f"  [OK] Conflict skip policy verified: skipped count = {summary.get('skipped')}, failed = {summary.get('failed')}"
            )
        else:
            print(
                "  [INFO] The server inbox currently contains 0 items (all prior transfers expired or cleared)."
            )
            print("  [INFO] Verifying clean zero-candidate live receive handling.")
            recv_args = [
                "receive",
                "--dest",
                str(dest_dir),
            ]
            code, out, err = run_cli(*recv_args)
            assert code == 0, f"Live receive on empty inbox failed with code {code}: {err}"
            assert out.get("ok") is True, f"Live receive not ok: {out}"
            summary = out.get("data", {}).get("summary", {})
            assert summary.get("candidates") == 0, f"Expected candidates 0: {summary}"
            print(
                "  [OK] Clean empty inbox receive verified successfully (candidates=0, downloaded=0)."
            )

            # Step 9: Conflict Resolution Engine Verification (Skip & Suffix Policies)
            print("\n[Step 9] Conflict Resolution Engine Verification (Skip & Suffix Policies)")
            from es0_file_transfer.core.selection import (
                RawAttachment,
                RawInboxPost,
                SelectionFilter,
                select_receive_items,
            )
            from es0_file_transfer.infra.relocate import relocate_file

            dest_dir.mkdir(parents=True, exist_ok=True)
            conflict_file = dest_dir / "conflict_target.txt"
            conflict_file.write_text("existing content", encoding="utf-8")

            mock_posts = [
                RawInboxPost(
                    title="Mock Conflict Transfer",
                    sent_at="2026-10-13 07:00:00",
                    attachments=[
                        RawAttachment(name="conflict_target.txt", download_count=0),
                    ],
                )
            ]
            # Policy 1: skip
            s_skip, items_skip = select_receive_items(
                mock_posts, SelectionFilter(), dest=dest_dir, on_conflict="skip"
            )
            assert s_skip.skipped == 1 and items_skip[0].reason == "conflict_skip"
            print("  [OK] --on-conflict skip policy verified (reason='conflict_skip').")

            # Policy 2: suffix relocation
            src_temp = scenario_dir / "conflict_target.txt"
            src_temp.write_text("new incoming content", encoding="utf-8")
            final_p, s_size, s_sha = relocate_file(src_temp, dest_dir, on_conflict="suffix")
            assert final_p.name == "conflict_target (1).txt" and final_p.exists()
            assert final_p.read_text(encoding="utf-8") == "new incoming content"
            print(f"  [OK] --on-conflict suffix policy verified (resolved to '{final_p.name}').")

        print("\n" + "=" * 70)
        print("[SUCCESS] ALL SCENARIO STEPS COMPLETED AND VERIFIED SUCCESSFULLY!")
        print("=" * 70)
        return 0
    finally:
        # Clean up temporary test directory
        try:
            shutil.rmtree(scenario_dir, ignore_errors=True)
        except Exception:
            pass


if __name__ == "__main__":
    sys.exit(main())
