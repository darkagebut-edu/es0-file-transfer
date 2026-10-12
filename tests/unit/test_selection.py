from es0_file_transfer.core.selection import (
    RawAttachment,
    RawInboxPost,
    SelectionFilter,
    select_receive_items,
)


def test_selection_no_filter_only_unread():
    posts = [
        RawInboxPost(
            title="Post 1",
            sent_at="2026-10-12 10:00:00",
            attachments=[
                RawAttachment(name="unread.txt", download_count=0),
                RawAttachment(name="read.txt", download_count=1),
            ],
        )
    ]
    summary, items = select_receive_items(posts, SelectionFilter())
    assert summary.candidates == 2
    assert summary.downloaded == 1
    assert summary.skipped == 1
    assert items[0].file_name == "unread.txt"
    assert items[0].action == "download"
    assert items[1].file_name == "read.txt"
    assert items[1].action == "skip"
    assert items[1].reason == "already_downloaded"


def test_selection_with_filter_allows_read():
    posts = [
        RawInboxPost(
            title="Weather report",
            sent_at="2026-10-12 10:00:00",
            attachments=[
                RawAttachment(name="weather.csv", download_count=1, download_limit=3),
            ],
        )
    ]
    filter_rule = SelectionFilter(title_contains="Weather")
    summary, items = select_receive_items(posts, filter_rule)
    assert summary.downloaded == 1
    assert items[0].action == "download"


def test_selection_limit_reached():
    posts = [
        RawInboxPost(
            title="Weather report",
            sent_at="2026-10-12 10:00:00",
            attachments=[
                RawAttachment(name="weather.csv", download_count=3, download_limit=3),
            ],
        )
    ]
    filter_rule = SelectionFilter(title_contains="Weather")
    summary, items = select_receive_items(posts, filter_rule)
    assert summary.downloaded == 0
    assert summary.skipped == 1
    assert items[0].reason == "limit_reached"


def test_selection_candidates_count_with_post_filter():
    posts = [
        RawInboxPost(
            title="Other announcement",
            sent_at="2026-10-12 10:00:00",
            attachments=[
                RawAttachment(name="a.txt", download_count=0),
                RawAttachment(name="b.txt", download_count=0),
            ],
        ),
        RawInboxPost(
            title="Matching report",
            sent_at="2026-10-12 10:05:00",
            attachments=[
                RawAttachment(name="report.pdf", download_count=0),
            ],
        ),
    ]
    filter_rule = SelectionFilter(title_contains="Matching")
    summary, items = select_receive_items(posts, filter_rule)
    assert summary.candidates == 3
    assert summary.downloaded == 1
    assert summary.skipped == 2
    assert len(items) == 1
    assert items[0].file_name == "report.pdf"


def test_selection_on_conflict_skip(tmp_path):
    dest = tmp_path / "dest"
    dest.mkdir()
    existing_file = dest / "existing.txt"
    existing_file.write_text("already here")

    posts = [
        RawInboxPost(
            title="Transfer",
            sent_at="2026-10-12 10:00:00",
            attachments=[
                RawAttachment(name="existing.txt", download_count=0),
                RawAttachment(name="brand_new.txt", download_count=0),
            ],
        )
    ]
    summary, items = select_receive_items(posts, SelectionFilter(), dest=dest, on_conflict="skip")
    assert summary.candidates == 2
    assert summary.downloaded == 1
    assert summary.skipped == 1

    skip_items = [it for it in items if it.action == "skip"]
    assert len(skip_items) == 1
    assert skip_items[0].file_name == "existing.txt"
    assert skip_items[0].reason == "conflict_skip"

    dl_items = [it for it in items if it.action == "download"]
    assert len(dl_items) == 1
    assert dl_items[0].file_name == "brand_new.txt"


def test_selection_max_exceeded():
    posts = [
        RawInboxPost(
            title="Batch",
            sent_at="2026-10-12 10:00:00",
            attachments=[RawAttachment(name=f"file_{i}.txt", download_count=0) for i in range(5)],
        )
    ]
    summary, items = select_receive_items(posts, SelectionFilter(), max_items=2)
    assert summary.candidates == 5
    assert summary.downloaded == 2
    assert summary.skipped == 3
    exceeded = [it for it in items if it.reason == "max_exceeded"]
    assert len(exceeded) == 3
