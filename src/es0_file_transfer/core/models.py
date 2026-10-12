"""Pydantic models for ES0-file-transfer CLI and JSON schemas."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class EnvelopeMeta(BaseModel):
    model_config = ConfigDict(extra="ignore")

    version: str
    profile: str
    run_id: str
    started_at: str
    duration_ms: int
    dry_run: bool = False


class ErrorDetails(BaseModel):
    model_config = ConfigDict(extra="ignore")

    code: str
    message: str
    hint: str = ""
    retryable: bool = False
    retry_after_sec: int | None = None
    details: dict[str, Any] = Field(default_factory=dict)


class SuccessEnvelope(BaseModel):
    model_config = ConfigDict(extra="ignore")

    ok: bool = True
    command: str
    data: Any
    warnings: list[str] = Field(default_factory=list)
    meta: EnvelopeMeta


class ErrorEnvelope(BaseModel):
    model_config = ConfigDict(extra="ignore")

    ok: bool = False
    command: str
    error: ErrorDetails
    meta: EnvelopeMeta


# --- Domain models ---


class FileMeta(BaseModel):
    model_config = ConfigDict(extra="ignore")

    path: str
    size: int
    sha256: str


class VerificationResult(BaseModel):
    model_config = ConfigDict(extra="ignore")

    performed: bool
    status: str  # approved | pending | rejected | not_found | skipped
    approval_state: str | None = None
    matched_title: str | None = None


class SendData(BaseModel):
    model_config = ConfigDict(extra="ignore")

    tx_id: str
    description: str
    files: list[FileMeta]
    count: int
    verification: VerificationResult


class ReceiveSummary(BaseModel):
    model_config = ConfigDict(extra="ignore")

    candidates: int
    downloaded: int
    skipped: int
    failed: int


class ReceiveItem(BaseModel):
    model_config = ConfigDict(extra="ignore")

    post_id: str
    file_id: str
    title: str
    sender: str = "(untrusted)"
    sent_at: str
    file_name: str
    size_text: str
    download_count: int
    download_limit: int
    action: str  # download | skip
    status: str  # ok | failed | planned
    reason: str | None = (
        None  # already_downloaded | limit_reached | filter_mismatch | max_exceeded | conflict_skip
    )
    final_path: str | None = None
    size: int | None = None
    sha256: str | None = None


class ReceiveData(BaseModel):
    model_config = ConfigDict(extra="ignore")

    source_dir: str
    dest: str
    filters: dict[str, Any]
    summary: ReceiveSummary
    items: list[ReceiveItem]


class ClipboardData(BaseModel):
    model_config = ConfigDict(extra="ignore")

    source: str
    length: int
    sha256: str
    sent_at: str


class SettingsData(BaseModel):
    model_config = ConfigDict(extra="ignore")

    download_dir: str
    session_timeout_min: int


class SettingsSetData(BaseModel):
    model_config = ConfigDict(extra="ignore")

    before: SettingsData
    after: SettingsData
    changed: list[str]


class HistoryItem(BaseModel):
    model_config = ConfigDict(extra="ignore")

    post_id: str
    title: str
    sent_at: str
    approval_state: str
    status: str
    file_count: int


class HistoryData(BaseModel):
    model_config = ConfigDict(extra="ignore")

    items: list[HistoryItem]
    truncated: bool = False


class CheckItem(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    ok: bool
    detail: str
    fix: str | None = None


class DoctorData(BaseModel):
    model_config = ConfigDict(extra="ignore")

    checks: list[CheckItem]
    dump_path: str | None = None


class SetupConfigData(BaseModel):
    model_config = ConfigDict(extra="ignore")

    config_path: str
    created: bool
    added_keys: list[str]
    preserved_keys: list[str]


class InstallTargetResult(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: str
    skill_dir: str
    copied: list[str]
    permissions_added: list[str]
    backup: str | None = None


class SetupInstallData(BaseModel):
    model_config = ConfigDict(extra="ignore")

    targets: list[InstallTargetResult]


class VersionData(BaseModel):
    model_config = ConfigDict(extra="ignore")

    version: str
    commit: str
    built_at: str
    python: str
