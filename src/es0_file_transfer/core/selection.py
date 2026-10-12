"""Selection logic for receive command."""

from __future__ import annotations

import datetime
from pathlib import Path
from typing import Pattern

from pydantic import BaseModel, ConfigDict, Field

from es0_file_transfer.core.ids import compute_file_id, compute_post_id
from es0_file_transfer.core.models import ReceiveItem, ReceiveSummary
from es0_file_transfer.core.validate import parse_iso_time


class RawAttachment(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: str
    size_text: str = ""
    download_count: int = 0
    download_limit: int = 3


class RawInboxPost(BaseModel):
    model_config = ConfigDict(extra="ignore")

    title: str
    sender: str = "(untrusted)"
    sent_at: str
    attachments: list[RawAttachment] = Field(default_factory=list)


class SelectionFilter(BaseModel):
    model_config = ConfigDict(extra="ignore")

    since: datetime.datetime | None = None
    until: datetime.datetime | None = None
    name_regex: Pattern[str] | None = None
    title_contains: str | None = None
    ids: list[str] | None = None

    def has_any_filter(self) -> bool:
        return any(
            [
                self.since is not None,
                self.until is not None,
                self.name_regex is not None,
                bool(self.title_contains),
                bool(self.ids),
            ]
        )


def select_receive_items(
    posts: list[RawInboxPost],
    filter_rule: SelectionFilter,
    max_items: int = 20,
    dest: Path | None = None,
    on_conflict: str = "suffix",
) -> tuple[ReceiveSummary, list[ReceiveItem]]:
    """
    Select items to download according to policy:
    - If no filters: only download_count == 0 items
    - If filters: allow download_count >= 0
    - If limit reached: skip (limit_reached)
    - If on_conflict == 'skip' and file exists in dest: skip (conflict_skip)
    - Filter AND matching
    - Max items limit
    """
    has_filters = filter_rule.has_any_filter()

    total_candidates = 0
    skipped_count = 0
    planned_items: list[ReceiveItem] = []

    for post in posts:
        post_id = compute_post_id(post.title, post.sent_at, post.sender)
        total_candidates += len(post.attachments)

        # Check post-level date filter
        post_dt: datetime.datetime | None = None
        if filter_rule.since or filter_rule.until:
            try:
                # Remove brackets or prefixes if needed
                post_dt = parse_iso_time(post.sent_at.replace(" ", "T"))
            except Exception:
                post_dt = None

            if filter_rule.since and post_dt and post_dt < filter_rule.since:
                skipped_count += len(post.attachments)
                continue
            if filter_rule.until and post_dt and post_dt > filter_rule.until:
                skipped_count += len(post.attachments)
                continue

        # Check title_contains
        if filter_rule.title_contains:
            if filter_rule.title_contains.lower() not in post.title.lower():
                skipped_count += len(post.attachments)
                continue

        for att in post.attachments:
            file_id = compute_file_id(post_id, att.name, att.size_text)

            # Check ID filter
            if filter_rule.ids:
                if post_id not in filter_rule.ids and file_id not in filter_rule.ids:
                    skipped_count += 1
                    continue

            # Check name_regex
            if filter_rule.name_regex:
                if not filter_rule.name_regex.search(att.name):
                    skipped_count += 1
                    continue

            # Check on_conflict == "skip"
            if dest is not None and on_conflict == "skip":
                dest_file = dest / att.name
                if dest_file.exists():
                    item = ReceiveItem(
                        post_id=post_id,
                        file_id=file_id,
                        title=post.title,
                        sender=post.sender,
                        sent_at=post.sent_at,
                        file_name=att.name,
                        size_text=att.size_text,
                        download_count=att.download_count,
                        download_limit=att.download_limit,
                        action="skip",
                        status="ok",
                        reason="conflict_skip",
                    )
                    planned_items.append(item)
                    skipped_count += 1
                    continue

            # Check download limits
            if att.download_limit > 0 and att.download_count >= att.download_limit:
                item = ReceiveItem(
                    post_id=post_id,
                    file_id=file_id,
                    title=post.title,
                    sender=post.sender,
                    sent_at=post.sent_at,
                    file_name=att.name,
                    size_text=att.size_text,
                    download_count=att.download_count,
                    download_limit=att.download_limit,
                    action="skip",
                    status="ok",
                    reason="limit_reached",
                )
                planned_items.append(item)
                skipped_count += 1
                continue

            # Check download_count policy
            if not has_filters and att.download_count > 0:
                item = ReceiveItem(
                    post_id=post_id,
                    file_id=file_id,
                    title=post.title,
                    sender=post.sender,
                    sent_at=post.sent_at,
                    file_name=att.name,
                    size_text=att.size_text,
                    download_count=att.download_count,
                    download_limit=att.download_limit,
                    action="skip",
                    status="ok",
                    reason="already_downloaded",
                )
                planned_items.append(item)
                skipped_count += 1
                continue

            # Check max items
            downloadable_count = sum(1 for it in planned_items if it.action == "download")
            if downloadable_count >= max_items:
                item = ReceiveItem(
                    post_id=post_id,
                    file_id=file_id,
                    title=post.title,
                    sender=post.sender,
                    sent_at=post.sent_at,
                    file_name=att.name,
                    size_text=att.size_text,
                    download_count=att.download_count,
                    download_limit=att.download_limit,
                    action="skip",
                    status="ok",
                    reason="max_exceeded",
                )
                planned_items.append(item)
                skipped_count += 1
                continue

            item = ReceiveItem(
                post_id=post_id,
                file_id=file_id,
                title=post.title,
                sender=post.sender,
                sent_at=post.sent_at,
                file_name=att.name,
                size_text=att.size_text,
                download_count=att.download_count,
                download_limit=att.download_limit,
                action="download",
                status="planned",
                reason=None,
            )
            planned_items.append(item)

    downloaded_count = sum(1 for it in planned_items if it.action == "download")
    summary = ReceiveSummary(
        candidates=total_candidates,
        downloaded=downloaded_count,
        skipped=skipped_count,
        failed=0,
    )
    return summary, planned_items
