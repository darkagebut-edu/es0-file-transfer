"""CLI main dispatcher and execution pipeline."""

from __future__ import annotations

import argparse
import datetime
import importlib.metadata
import sys
import time
import uuid
from typing import Any, NoReturn

from es0_file_transfer.cli import envelope
from es0_file_transfer.cli.commands import (
    clipboard,
    doctor,
    history,
    receive,
    schema,
    send,
    settings,
    setup,
    version,
)
from es0_file_transfer.core.errors import Es0Error
from es0_file_transfer.core.models import EnvelopeMeta
from es0_file_transfer.infra.audit_log import append_audit_log
from es0_file_transfer.infra.config import load_config
from es0_file_transfer.infra.lock import SingleInstanceLock
from es0_file_transfer.ports.driver import FtcDriver


def get_current_iso_time() -> str:
    """Return ISO 8601 with +09:00 timezone."""
    tz_kst = datetime.timezone(datetime.timedelta(hours=9))
    return datetime.datetime.now(tz_kst).isoformat()


class Es0ArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        raise Es0Error("E_INPUT", message, hint="Run with --help to see valid usage")


def build_parser() -> argparse.ArgumentParser:
    parser = Es0ArgumentParser(
        prog="es0-file-transfer",
        description="ES0-file-transfer CLI for FTC/i-oneNet",
        add_help=True,
    )

    # Global options
    parser.add_argument("--config", help="Path to config.ini")
    parser.add_argument(
        "--profile", choices=["internet", "intranet"], help="Override network profile"
    )
    parser.add_argument("--timeout", type=int, help="Override UI timeout (seconds, 1..600)")
    parser.add_argument("--fields", help="Comma-separated field names to keep in output")

    subparsers = parser.add_subparsers(dest="command", required=True)

    # Subcommands
    send.register(subparsers.add_parser("send", help="Send files to self"))
    receive.register(subparsers.add_parser("receive", help="Receive unread files from inbox"))
    clipboard.register(subparsers.add_parser("clipboard", help="Send clipboard data"))
    settings.register(subparsers.add_parser("settings", help="Get or set FTC settings"))
    history.register(subparsers.add_parser("history", help="List sent mailbox history"))
    doctor.register(subparsers.add_parser("doctor", help="Run system diagnostics"))
    setup.register(subparsers.add_parser("setup", help="Initial setup and harness installation"))
    schema.register(subparsers.add_parser("schema", help="Output JSON Schema"))
    version.register(subparsers.add_parser("version", help="Output version info"))

    return parser


def main(argv: list[str] | None = None, driver: FtcDriver | None = None) -> int:
    if argv is None:
        argv = sys.argv[1:]

    start_time = time.time()
    started_at_str = get_current_iso_time()
    run_id = f"r-{uuid.uuid4().hex[:4]}"

    try:
        pkg_version = importlib.metadata.version("es0-file-transfer")
    except Exception:
        pkg_version = "0.1.0"

    cmd_name = argv[0] if argv else "unknown"

    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except Es0Error as e:
        duration_ms = int((time.time() - start_time) * 1000)
        meta = EnvelopeMeta(
            version=pkg_version,
            profile="unknown",
            run_id=run_id,
            started_at=started_at_str,
            duration_ms=duration_ms,
            dry_run=False,
        )
        envelope.print_error(
            command=cmd_name,
            code=e.code,
            message=e.message,
            hint=e.hint,
            retryable=e.retryable,
            meta=meta,
        )
        return e.exit_code
    except SystemExit as se:
        duration_ms = int((time.time() - start_time) * 1000)
        meta = EnvelopeMeta(
            version=pkg_version,
            profile="unknown",
            run_id=run_id,
            started_at=started_at_str,
            duration_ms=duration_ms,
            dry_run=False,
        )
        if se.code == 0:
            return 0
        envelope.print_error(
            command=cmd_name,
            code="E_INPUT",
            message="Invalid arguments or options",
            hint="Run with --help to see valid usage",
            meta=meta,
        )
        return 2

    command = args.command
    is_dry_run = getattr(args, "dry_run", False)
    fields_list = [f.strip() for f in args.fields.split(",") if f.strip()] if args.fields else None

    # Handle schema and version without config
    if command in ("schema", "version"):
        duration_ms = int((time.time() - start_time) * 1000)
        meta = EnvelopeMeta(
            version=pkg_version,
            profile="none",
            run_id=run_id,
            started_at=started_at_str,
            duration_ms=duration_ms,
            dry_run=False,
        )
        res_data: Any
        if command == "schema":
            res_data = schema.execute(args)
        else:
            res_data = version.execute(args)
        envelope.print_success(command=command, data=res_data, meta=meta, fields=fields_list)
        return 0

    # Load configuration
    try:
        config = load_config(
            explicit_path=args.config,
            profile_override=args.profile,
            timeout_override=args.timeout,
        )
    except Es0Error as e:
        duration_ms = int((time.time() - start_time) * 1000)
        meta = EnvelopeMeta(
            version=pkg_version,
            profile=args.profile or "internet",
            run_id=run_id,
            started_at=started_at_str,
            duration_ms=duration_ms,
            dry_run=is_dry_run,
        )
        envelope.print_error(
            command=command,
            code=e.code,
            message=e.message,
            hint=e.hint,
            retryable=e.retryable,
            meta=meta,
        )
        return e.exit_code

    profile_name = config.ftc.profile

    # Handle setup command
    if command == "setup":
        duration_ms = int((time.time() - start_time) * 1000)
        meta = EnvelopeMeta(
            version=pkg_version,
            profile=profile_name,
            run_id=run_id,
            started_at=started_at_str,
            duration_ms=duration_ms,
            dry_run=is_dry_run,
        )
        try:
            res_data = setup.execute(args)
            envelope.print_success(
                command=command,
                data=res_data,
                meta=meta,
                warnings=config.warnings,
                fields=fields_list,
            )
            return 0
        except Es0Error as e:
            envelope.print_error(
                command=command,
                code=e.code,
                message=e.message,
                hint=e.hint,
                retryable=e.retryable,
                meta=meta,
            )
            return e.exit_code

    # Build driver if not provided
    active_driver = driver
    if active_driver is None:
        from es0_file_transfer.adapters.uia.driver import UiaFtcDriver

        active_driver = UiaFtcDriver(config)

    # Determine if mutex lock is required
    requires_lock = True
    if command == "send" and is_dry_run:
        requires_lock = False
    elif command == "clipboard" and is_dry_run:
        requires_lock = False
    elif command == "doctor" and not getattr(args, "dump_ui", None):
        requires_lock = False

    def run_command() -> Any:
        if command == "send":
            return send.execute(args, config, active_driver)
        elif command == "receive":
            return receive.execute(args, config, active_driver)
        elif command == "clipboard":
            return clipboard.execute(args, config, active_driver)
        elif command == "settings":
            return settings.execute(args, config, active_driver)
        elif command == "history":
            return history.execute(args, config, active_driver)
        elif command == "doctor":
            return doctor.execute(args, config, active_driver)
        else:
            raise Es0Error("E_INPUT", f"Unknown command: '{command}'")

    try:
        try:
            if requires_lock:
                with SingleInstanceLock():
                    result_data = run_command()
            else:
                result_data = run_command()
        finally:
            if requires_lock and hasattr(active_driver, "cleanup"):
                try:
                    active_driver.cleanup()
                except Exception:
                    pass

        duration_ms = int((time.time() - start_time) * 1000)
        meta = EnvelopeMeta(
            version=pkg_version,
            profile=profile_name,
            run_id=run_id,
            started_at=started_at_str,
            duration_ms=duration_ms,
            dry_run=is_dry_run,
        )

        envelope.print_success(
            command=command,
            data=result_data,
            meta=meta,
            warnings=config.warnings,
            fields=fields_list,
        )
        append_audit_log(
            {
                "run_id": run_id,
                "command": command,
                "started_at": started_at_str,
                "duration_ms": duration_ms,
                "ok": True,
                "dry_run": is_dry_run,
            }
        )
        return 0

    except Es0Error as e:
        duration_ms = int((time.time() - start_time) * 1000)
        meta = EnvelopeMeta(
            version=pkg_version,
            profile=profile_name,
            run_id=run_id,
            started_at=started_at_str,
            duration_ms=duration_ms,
            dry_run=is_dry_run,
        )
        if e.code == "E_PARTIAL":
            envelope.print_partial(
                command=command,
                data=e.details,
                error_details={"message": e.message, "details": e.details},
                meta=meta,
                fields=fields_list,
            )
        else:
            envelope.print_error(
                command=command,
                code=e.code,
                message=e.message,
                hint=e.hint,
                retryable=e.retryable,
                retry_after_sec=e.retry_after_sec,
                details=e.details,
                meta=meta,
            )
        append_audit_log(
            {
                "run_id": run_id,
                "command": command,
                "started_at": started_at_str,
                "duration_ms": duration_ms,
                "ok": False,
                "error_code": e.code,
                "message": e.message,
                "dry_run": is_dry_run,
            }
        )
        return e.exit_code

    except Exception as exc:
        duration_ms = int((time.time() - start_time) * 1000)
        meta = EnvelopeMeta(
            version=pkg_version,
            profile=profile_name,
            run_id=run_id,
            started_at=started_at_str,
            duration_ms=duration_ms,
            dry_run=is_dry_run,
        )
        envelope.print_error(
            command=command,
            code="E_INTERNAL",
            message=f"Unexpected internal error: {exc}",
            hint="Please report this issue with the logs",
            meta=meta,
        )
        append_audit_log(
            {
                "run_id": run_id,
                "command": command,
                "started_at": started_at_str,
                "duration_ms": duration_ms,
                "ok": False,
                "error_code": "E_INTERNAL",
                "message": str(exc),
                "dry_run": is_dry_run,
            }
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
