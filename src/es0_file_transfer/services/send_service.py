"""Send service implementation."""

from __future__ import annotations

import time
from pathlib import Path

from es0_file_transfer.core.errors import Es0Error
from es0_file_transfer.core.models import FileMeta, SendData, VerificationResult
from es0_file_transfer.core.naming import generate_description, generate_tx_id
from es0_file_transfer.infra.relocate import compute_sha256
from es0_file_transfer.ports.driver import FtcDriver


class SendService:
    def __init__(self, driver: FtcDriver) -> None:
        self.driver = driver

    def execute(
        self,
        paths: list[Path],
        title_prefix: str = "망간전송 자동화",
        desc: str | None = None,
        verify: bool = True,
        dry_run: bool = False,
    ) -> SendData:
        # Collect all files (expanding folders)
        files_to_send: list[Path] = []
        for p in paths:
            if p.is_dir():
                for sub in p.rglob("*"):
                    if sub.is_file():
                        files_to_send.append(sub)
            elif p.is_file():
                files_to_send.append(p)
            else:
                raise Es0Error("E_INPUT", f"Path does not exist: {p}")

        if not files_to_send:
            raise Es0Error("E_INPUT", "No files found to send")

        # Compute metadata
        file_metas: list[FileMeta] = []
        for f in files_to_send:
            size = f.stat().st_size
            sha = compute_sha256(f)
            file_metas.append(FileMeta(path=str(f.resolve()), size=size, sha256=sha))

        tx_id = generate_tx_id(title_prefix)
        description = generate_description([f.name for f in files_to_send], desc)

        if dry_run:
            return SendData(
                tx_id=tx_id,
                description=description,
                files=file_metas,
                count=len(file_metas),
                verification=VerificationResult(performed=False, status="skipped"),
            )

        # Real execution
        self.driver.ensure_session()
        try:
            self.driver.send_to_me(files_to_send, tx_id, description)

            ver_res = VerificationResult(performed=False, status="skipped")
            if verify:
                matched = None
                verify_deadline = time.time() + 35.0
                ts_part = tx_id.split(" - ")[-1]
                first_check = True
                while time.time() < verify_deadline:
                    time.sleep(0.3 if first_check else 0.8)
                    first_check = False
                    sent_list = self.driver.list_sent(limit=10)
                    for s in sent_list:
                        if ts_part in s.title or tx_id in s.title or title_prefix in s.title:
                            matched = s
                            break
                    if matched:
                        break

                if matched:
                    if matched.status == "rejected":
                        raise Es0Error(
                            "E_VERIFY_REJECTED",
                            f"Sent transfer was rejected with approval state '{matched.approval_state}'",
                            details={
                                "approval_state": matched.approval_state,
                                "title": matched.title,
                            },
                        )
                    ver_res = VerificationResult(
                        performed=True,
                        status=matched.status,
                        approval_state=matched.approval_state,
                        matched_title=matched.title,
                    )
                else:
                    ver_res = VerificationResult(
                        performed=True,
                        status="not_found",
                        approval_state=None,
                        matched_title=None,
                    )

            return SendData(
                tx_id=tx_id,
                description=description,
                files=file_metas,
                count=len(file_metas),
                verification=ver_res,
            )
        finally:
            if hasattr(self.driver, "cleanup"):
                try:
                    self.driver.cleanup()
                except Exception:
                    pass
