"""Settings service implementation."""

from __future__ import annotations

from pathlib import Path

from es0_file_transfer.core.models import SettingsData, SettingsSetData
from es0_file_transfer.ports.driver import FtcDriver


class SettingsService:
    def __init__(self, driver: FtcDriver) -> None:
        self.driver = driver

    def get(self) -> SettingsData:
        self.driver.ensure_session()
        try:
            st = self.driver.get_settings()
            return SettingsData(
                download_dir=str(st.download_dir),
                session_timeout_min=st.session_timeout_min,
            )
        finally:
            if hasattr(self.driver, "cleanup"):
                try:
                    self.driver.cleanup()
                except Exception:
                    pass

    def set(
        self,
        download_dir: Path | None = None,
        session_timeout: int | None = None,
        dry_run: bool = False,
    ) -> SettingsSetData:
        self.driver.ensure_session()
        try:
            cur = self.driver.get_settings()
            before = SettingsData(
                download_dir=str(cur.download_dir),
                session_timeout_min=cur.session_timeout_min,
            )

            changed: list[str] = []
            if download_dir is not None:
                changed.append("download_dir")
            if session_timeout is not None:
                changed.append("session_timeout_min")

            if dry_run:
                planned_dir = str(download_dir) if download_dir else before.download_dir
                planned_timeout = (
                    session_timeout if session_timeout is not None else before.session_timeout_min
                )
                after = SettingsData(download_dir=planned_dir, session_timeout_min=planned_timeout)
                return SettingsSetData(before=before, after=after, changed=changed)

            new_st = self.driver.set_settings(download_dir, session_timeout)
            after = SettingsData(
                download_dir=str(new_st.download_dir),
                session_timeout_min=new_st.session_timeout_min,
            )
            return SettingsSetData(before=before, after=after, changed=changed)
        finally:
            if hasattr(self.driver, "cleanup"):
                try:
                    self.driver.cleanup()
                except Exception:
                    pass
