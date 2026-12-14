"""Common check protocol and built-in implementation."""

import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

from ret.config import (
    ArtifactExistsCheck,
    Check,
    CommandCheck,
    ForbiddenFileCheck,
    GitCleanCheck,
    RequiredFileCheck,
    VersionMatchCheck,
)
from ret.domain.models import CheckResult, ErrorInfo, Status
from ret.domain.paths import contained
from ret.errors import ArtifactNotFoundError, OperationError
from ret.evidence.artifacts import discover
from ret.execution.capture import CaptureBudget
from ret.execution.process import run_process
from ret.git import inspect_git


class CheckRunner(Protocol):
    def __call__(self, check: Check, root: Path, version: str, output: str) -> CheckResult: ...


def run_check(
    check: Check, root: Path, version: str, output: str, *, budget: CaptureBudget | None = None
) -> CheckResult:
    started = datetime.now(UTC)
    clock = time.monotonic()
    status: Status = "passed"
    summary = "Check passed."
    error: ErrorInfo | None = None
    exit_code: int | None = None
    stdout: str | None = None
    stderr: str | None = None
    truncated = False
    try:
        if isinstance(check, CommandCheck):
            result = run_process(
                check.command,
                root,
                check.timeout_seconds,
                capture=check.capture_output,
                limit=check.max_output_bytes,
                budget=budget,
                encoding=check.output_encoding,
            )
            status, exit_code = result.status, result.exit_code
            stdout, stderr, truncated = result.stdout, result.stderr, result.truncated
            summary = {
                "passed": "Command completed successfully.",
                "failed": "Command returned a nonzero exit code.",
                "timed_out": "Command exceeded its timeout.",
                "cancelled": "Command interrupted.",
                "error": "Command could not execute or capture output.",
            }[status]
            if truncated:
                summary += " Captured output truncated by a stream/run limit or stopped drain."
            if result.decoding_errors:
                summary += f" Output decoding ({check.output_encoding}) used visible byte escapes."
            if result.cleanup_errors:
                summary += " Cleanup diagnostics: " + ", ".join(result.cleanup_errors) + "."
            if status in {"error", "timed_out", "cancelled"} or result.cleanup_errors:
                error = ErrorInfo(code=result.error_code or status, message=summary)
        elif isinstance(check, (RequiredFileCheck, ForbiddenFileCheck, VersionMatchCheck)):
            path = contained(root, check.path)
            if isinstance(check, RequiredFileCheck):
                status = "passed" if path.is_file() else "failed"
                summary = (
                    "Required regular file exists."
                    if status == "passed"
                    else "Required regular file is missing."
                )
            elif isinstance(check, ForbiddenFileCheck):
                status = "failed" if path.exists() else "passed"
                summary = (
                    "Forbidden path exists." if status == "failed" else "Forbidden path is absent."
                )
            else:
                if not path.is_file():
                    raise OperationError("Version input must be a regular file.")
                with path.open("rb") as stream:
                    data = stream.read(65537)
                if len(data) > 65536:
                    raise OperationError("Version file exceeds 64 KiB.")
                status = "passed" if data.decode("utf-8").strip() == version else "failed"
                summary = (
                    "Version matches."
                    if status == "passed"
                    else "Version does not match project.version."
                )
        elif isinstance(check, ArtifactExistsCheck):
            try:
                discover(root, [check.pattern], contained(root, output))
                summary = "Artifact pattern matches regular files."
            except ArtifactNotFoundError:
                status, summary = "failed", "Artifact pattern matched no regular files."
        elif isinstance(check, GitCleanCheck):
            git = inspect_git(root, output)
            if not git.available:
                raise OperationError(
                    "Git status unavailable; check Git installation and worktree root."
                )
            status = "failed" if git.dirty else "passed"
            summary = "Git worktree is dirty." if git.dirty else "Git worktree is clean."
    except OperationError as exc:
        status = "error"
        summary = str(exc)
        error = ErrorInfo(code="check_input_error", message=summary)
    except (OSError, UnicodeError):
        status = "error"
        summary = "Check could not access safe input; check paths, links, encoding and permissions."
        error = ErrorInfo(code="check_input_error", message=summary)
    except KeyboardInterrupt:
        status, summary = "cancelled", "Check interrupted."
        error = ErrorInfo(code="cancelled", message=summary)
    return CheckResult(
        id=check.id,
        type=check.type,
        status=status,
        started_at=started,
        finished_at=datetime.now(UTC),
        duration_seconds=time.monotonic() - clock,
        exit_code=exit_code,
        summary=summary,
        error=error,
        stdout=stdout,
        stderr=stderr,
        output_truncated=truncated,
    )
