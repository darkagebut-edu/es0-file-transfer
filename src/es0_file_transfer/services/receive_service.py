"""Receive service implementation."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from es0_file_transfer.core.errors import Es0Error
from es0_file_transfer.core.models import ReceiveData, ReceiveItem, ReceiveSummary
from es0_file_transfer.core.selection import (
    RawAttachment,
    RawInboxPost,
    SelectionFilter,
    select_receive_items,
)
from es0_file_transfer.infra.paths import is_same_path
from es0_file_transfer.infra.relocate import (
    ConflictSkipError,
    compute_sha256,
    relocate_file,
    snapshot_dir,
    wait_new_file,
)
from es0_file_transfer.ports.driver import FtcDriver


class ReceiveService:
    def __init__(self, driver: FtcDriver) -> None:
        self.driver = driver

    def execute(
        self,
        dest: Path | None = None,
        filter_rule: SelectionFilter | None = None,
        max_items: int = 20,
        on_conflict: str = "suffix",
        dry_run: bool = False,
    ) -> ReceiveData:
        if filter_rule is None:
            filter_rule = SelectionFilter()

        self.driver.ensure_session()
        try:
            if hasattr(self.driver, "get_download_dir"):
                download_dir = self.driver.get_download_dir()
            else:
                download_dir = self.driver.get_settings().download_dir

            effective_dest = dest if dest is not None else download_dir
            if effective_dest.is_file():
                raise Es0Error(
                    "E_INPUT",
                    f"Destination path must be a directory, but is an existing file: {effective_dest}",
                    hint="Specify a valid directory path for dest",
                )
            is_same_dir = (dest is None) or is_same_path(dest, download_dir)

            limit_val = max(max_items * 2, 50)
            try:
                inbox_posts = self.driver.list_inbox(limit=limit_val, filter_rule=filter_rule)
            except TypeError:
                inbox_posts = self.driver.list_inbox(limit=limit_val)

            # Convert to raw posts for selection
            raw_posts: list[RawInboxPost] = []
            for p in inbox_posts:
                raw_atts = [
                    RawAttachment(
                        name=a.name,
                        size_text=a.size_text,
                        download_count=a.download_count,
                        download_limit=a.download_limit,
                    )
                    for a in p.attachments
                ]
                raw_posts.append(
                    RawInboxPost(
                        title=p.title,
                        sender=p.sender,
                        sent_at=p.sent_at,
                        attachments=raw_atts,
                    )
                )

            summary, planned_items = select_receive_items(
                raw_posts,
                filter_rule,
                max_items=max_items,
                dest=effective_dest,
                on_conflict=on_conflict,
            )

            filters_dict: dict[str, Any] = {}
            if filter_rule.since:
                filters_dict["since"] = filter_rule.since.isoformat()
            if filter_rule.until:
                filters_dict["until"] = filter_rule.until.isoformat()
            if filter_rule.name_regex:
                filters_dict["name_regex"] = filter_rule.name_regex.pattern
            if filter_rule.title_contains:
                filters_dict["title_contains"] = filter_rule.title_contains
            if filter_rule.ids:
                filters_dict["ids"] = filter_rule.ids

            if dry_run:
                return ReceiveData(
                    source_dir=str(download_dir),
                    dest=str(effective_dest.resolve()),
                    filters=filters_dict,
                    summary=summary,
                    items=planned_items,
                )

            # Real execution: download each planned item
            effective_dest.mkdir(parents=True, exist_ok=True)
            executed_items: list[ReceiveItem] = []
            downloaded_count = 0
            failed_count = 0
            skipped_count = summary.skipped

            for item in planned_items:
                if item.action != "download":
                    executed_items.append(item.model_copy(update={"status": "ok"}))
                    continue

                # Find matching post and attachment from inbox_posts (prefer exact post_id match)
                matched_post = None
                matched_att = None
                for p in inbox_posts:
                    if p.post_id == item.post_id:
                        for a in p.attachments:
                            if a.name == item.file_name:
                                matched_post = p
                                matched_att = a
                                break
                    if matched_post:
                        break
                if not matched_post:
                    for p in inbox_posts:
                        if p.title == item.title:
                            for a in p.attachments:
                                if a.name == item.file_name:
                                    matched_post = p
                                    matched_att = a
                                    break
                        if matched_post:
                            break

                if not matched_post or not matched_att:
                    item_failed = item.model_copy(update={"status": "failed"})
                    executed_items.append(item_failed)
                    failed_count += 1
                    continue

                before_snap = snapshot_dir(download_dir)
                try:
                    self.driver.download(matched_post, matched_att)

                    def _poll_handler(
                        poll_idx: int,
                        elapsed: float,
                        _post: Any = matched_post,
                        _att: Any = matched_att,
                    ) -> None:
                        if poll_idx % 4 == 0 and hasattr(self.driver, "dismiss_popups"):
                            self.driver.dismiss_popups(duration_sec=0.15)
                        if poll_idx in (20, 45):
                            self.driver.download(_post, _att)

                    new_file = wait_new_file(
                        download_dir,
                        item.file_name,
                        before_snap,
                        timeout_sec=60,
                        on_poll=_poll_handler,
                    )
                    # Dismiss any completion popup that appeared when file finished writing to disk
                    if hasattr(self.driver, "dismiss_popups"):
                        self.driver.dismiss_popups(duration_sec=0.5)
                    if is_same_dir:
                        size = new_file.stat().st_size
                        sha256 = compute_sha256(new_file)
                        final_path = new_file
                    else:
                        final_path, size, sha256 = relocate_file(
                            new_file, effective_dest, on_conflict=on_conflict
                        )
                    item_ok = item.model_copy(
                        update={
                            "status": "ok",
                            "final_path": str(final_path),
                            "size": size,
                            "sha256": sha256,
                        }
                    )
                    executed_items.append(item_ok)
                    downloaded_count += 1
                except ConflictSkipError:
                    if hasattr(self.driver, "dismiss_popups"):
                        self.driver.dismiss_popups(duration_sec=0.3)
                    item_skipped = item.model_copy(
                        update={"action": "skip", "status": "ok", "reason": "conflict_skip"}
                    )
                    executed_items.append(item_skipped)
                    skipped_count += 1
                except Exception as exc:
                    if hasattr(self.driver, "dismiss_popups"):
                        self.driver.dismiss_popups(duration_sec=0.3)
                    item_failed = item.model_copy(update={"status": "failed", "reason": str(exc)})
                    executed_items.append(item_failed)
                    failed_count += 1

            final_summary = ReceiveSummary(
                candidates=summary.candidates,
                downloaded=downloaded_count,
                skipped=skipped_count,
                failed=failed_count,
            )

            res = ReceiveData(
                source_dir=str(download_dir),
                dest=str(effective_dest.resolve()),
                filters=filters_dict,
                summary=final_summary,
                items=executed_items,
            )

            if failed_count > 0 and downloaded_count > 0:
                raise Es0Error(
                    "E_PARTIAL",
                    f"Partial receive failure: {failed_count} files failed out of {downloaded_count + failed_count}",
                    details=res.model_dump(),
                )
            elif failed_count > 0 and downloaded_count == 0:
                raise Es0Error(
                    "E_FS",
                    f"Failed to receive files: {failed_count} files failed",
                    details=res.model_dump(),
                )

            return res
        finally:
            if hasattr(self.driver, "cleanup"):
                try:
                    self.driver.cleanup()
                except Exception:
                    pass
