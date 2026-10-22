"""History service implementation."""

from __future__ import annotations

import datetime

from es0_file_transfer.core.models import HistoryData, HistoryItem
from es0_file_transfer.core.validate import parse_iso_time
from es0_file_transfer.ports.driver import FtcDriver


class HistoryService:
    def __init__(self, driver: FtcDriver) -> None:
        self.driver = driver

    def execute(
        self,
        limit: int = 10,
        since: datetime.datetime | None = None,
        until: datetime.datetime | None = None,
        title_contains: str | None = None,
    ) -> HistoryData:
        self.driver.ensure_session()
        try:
            sent_posts = self.driver.list_sent(limit=max(limit * 2, 50))

            items: list[HistoryItem] = []
            for p in sent_posts:
                # Date filter
                if since or until:
                    try:
                        dt = parse_iso_time(p.sent_at.replace(" ", "T"))
                        if since and dt < since:
                            continue
                        if until and dt > until:
                            continue
                    except Exception:
                        pass

                # Title filter
                if title_contains and title_contains.lower() not in p.title.lower():
                    continue

                items.append(
                    HistoryItem(
                        post_id=p.post_id,
                        title=p.title,
                        sent_at=p.sent_at,
                        approval_state=p.approval_state,
                        status=p.status,
                        file_count=p.file_count,
                    )
                )

            truncated = len(items) > limit
            return HistoryData(items=items[:limit], truncated=truncated)
        finally:
            if hasattr(self.driver, "cleanup"):
                try:
                    self.driver.cleanup()
                except Exception:
                    pass
