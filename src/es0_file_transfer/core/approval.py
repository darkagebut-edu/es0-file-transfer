"""Approval state mapping and cleaning."""

from __future__ import annotations

import re

HTML_TAG_PATTERN = re.compile(r"<[^>]+>")

APPROVED_STATES = {
    "결재 완료",
    "결재완료",
    "결재완료(사후 확인)",
    "결재완료(사후확인)",
    "결재 예외",
    "결재예외",
    "관리자 승인",
    "관리자승인",
}

PENDING_STATES = {
    "결재 대기",
    "결재대기",
    "진행 중",
    "진행중",
    "기안",
}

REJECTED_STATES = {
    "반려",
    "관리자 반려",
    "관리자반려",
    "회수",
}


def clean_approval_text(text: str) -> str:
    """Remove HTML tags like <color=...> and strip."""
    no_html = HTML_TAG_PATTERN.sub("", text)
    return " ".join(no_html.split())


def map_approval_status(raw_text: str) -> tuple[str, str]:
    """
    Parse approval text and return (status, cleaned_text).
    status is one of: approved, pending, rejected, unknown.
    """
    cleaned = clean_approval_text(raw_text)

    # Check approval state within text (e.g. '[결재 상태 : 결재 예외]')
    m = re.search(r"결재\s*상태\s*:\s*([^\]]+)", cleaned)
    candidate = m.group(1).strip() if m else cleaned

    if candidate in APPROVED_STATES:
        return "approved", candidate
    if candidate in PENDING_STATES:
        return "pending", candidate
    if candidate in REJECTED_STATES:
        return "rejected", candidate

    # Partial substring matches
    for state in APPROVED_STATES:
        if state in candidate:
            return "approved", candidate
    for state in PENDING_STATES:
        if state in candidate:
            return "pending", candidate
    for state in REJECTED_STATES:
        if state in candidate:
            return "rejected", candidate

    return "unknown", candidate
