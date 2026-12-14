"""Own the child lifecycle, drain without blocking shutdown, and retain bounded output."""

import os
import shutil
import signal
import subprocess
import sys
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from types import FrameType
from typing import IO

from ret.domain.encoding import OutputEncoding
from ret.domain.models import Status
from ret.execution.capture import CaptureBudget

ENVIRONMENT_KEYS = (
    "PATH",
    "SYSTEMROOT",
    "WINDIR",
    "COMSPEC",
    "PATHEXT",
    "TMP",
    "TEMP",
    "TMPDIR",
    "LANG",
    "LC_ALL",
)
DRAIN_GRACE_SECONDS = 0.5
CLEANUP_WAIT_SECONDS = 2.0
WORKER_STOP_SECONDS = 0.5
WINDOWS_WAIT_SECONDS = 0.1


@dataclass(frozen=True)
class ProcessResult:
    status: Status
    exit_code: int | None
    stdout: str | None = None
    stderr: str | None = None
    truncated: bool = False
    error_code: str | None = None
    cleanup_errors: tuple[str, ...] = ()
    decoding_errors: bool = False


def _terminate_owned(process: subprocess.Popen[bytes]) -> None:
    """Keep unavailable POSIX APIs behind a type-checkable platform boundary."""
    if sys.platform == "win32":
        if process.poll() is None:
            process.kill()
    elif os.name == "posix":
        os.killpg(process.pid, signal.SIGKILL)


def _decode_output(buffer: bytearray, encoding: OutputEncoding) -> tuple[str, bool]:
    try:
        return buffer.decode(encoding), False
    except UnicodeDecodeError:
        return buffer.decode(encoding, errors="backslashreplace"), True


def _wait_owned(process: subprocess.Popen[bytes], timeout: int) -> int:
    if sys.platform != "win32":
        return process.wait(timeout=timeout)
    # Windows' blocking process wait can defer Python's SIGINT handling. Short
    # waits return control to Python while keeping one monotonic timeout budget.
    deadline = time.monotonic() + timeout
    while True:
        remaining = max(0.0, deadline - time.monotonic())
        try:
            return process.wait(timeout=min(WINDOWS_WAIT_SECONDS, remaining))
        except subprocess.TimeoutExpired:
            if time.monotonic() >= deadline:
                raise


@contextmanager
def _defer_interrupts() -> Iterator[list[bool]]:
    """Record repeated SIGINT while acquiring ownership or performing bounded cleanup."""
    interrupted = [False]
    if threading.current_thread() is not threading.main_thread():
        yield interrupted
        return

    def record(signum: int, frame: FrameType | None) -> None:
        interrupted[0] = True

    previous = signal.signal(signal.SIGINT, record)
    try:
        yield interrupted
    finally:
        signal.signal(signal.SIGINT, previous)


def _join_workers(threads: list[threading.Thread], seconds: float) -> None:
    deadline = time.monotonic() + seconds
    for thread in threads:
        thread.join(timeout=max(0.0, deadline - time.monotonic()))


def _cleanup(
    process: subprocess.Popen[bytes],
    threads: list[threading.Thread],
    streams: list[IO[bytes]],
    stop: threading.Event,
) -> tuple[tuple[str, ...], bool]:
    errors: list[str] = []
    with _defer_interrupts() as interrupted:
        try:
            # This group belongs to the Popen started with start_new_session=True.
            _terminate_owned(process)
        except ProcessLookupError:
            pass
        except OSError:
            errors.append("process_termination_failed")
        try:
            process.wait(timeout=CLEANUP_WAIT_SECONDS)
        except subprocess.TimeoutExpired:
            errors.append("child_reap_timeout")
        except OSError:
            errors.append("child_reap_failed")
        try:
            _join_workers(threads, WORKER_STOP_SECONDS)
        finally:
            stop.set()
        _join_workers(threads, WORKER_STOP_SECONDS)
        if any(thread.is_alive() for thread in threads):
            errors.append("output_worker_shutdown_failed")
        # Drainers own their streams. Close only streams whose worker never started.
        for stream in streams[len(threads) :]:
            try:
                stream.close()
            except OSError:
                errors.append("output_close_failed")
    return tuple(errors), interrupted[0]


def run_process(
    argv: list[str],
    root: Path,
    timeout: int,
    *,
    capture: bool = False,
    limit: int = 65536,
    budget: CaptureBudget | None = None,
    encoding: OutputEncoding = "utf-8",
    git_discovery_ceiling: Path | None = None,
) -> ProcessResult:
    if os.name == "nt":
        resolved = shutil.which(argv[0], path=str(root) + os.pathsep + os.environ.get("PATH", ""))
        if Path(resolved or argv[0]).suffix.lower() in {".bat", ".cmd"}:
            return ProcessResult("error", None, error_code="batch_file_unsupported")
    environment = {key: os.environ[key] for key in ENVIRONMENT_KEYS if key in os.environ}
    # Fixed by RET, never inherited from arbitrary Python startup settings. This
    # controls Python stdio only; other programs must use their declared codec.
    environment["PYTHONIOENCODING"] = f"{encoding}:strict"
    if git_discovery_ceiling is not None:
        # RET's Git preflight supplies this bound. Never inherit a caller override.
        environment["GIT_CEILING_DIRECTORIES"] = git_discovery_ceiling.as_posix()
    retention = budget if budget is not None else CaptureBudget()
    buffers = [bytearray(), bytearray()]
    truncated = [False, False]
    read_failed = [False, False]
    drain_stopped = [False, False]
    stop = threading.Event()
    threads: list[threading.Thread] = []
    streams: list[IO[bytes]] = []
    process: subprocess.Popen[bytes] | None = None
    status: Status = "error"
    error_code: str | None = None
    launch_error: str | None = None
    cleanup_errors: tuple[str, ...] = ()

    def drain(stream: IO[bytes], index: int) -> None:
        eof = False
        try:
            while not stop.is_set():
                try:
                    chunk = os.read(stream.fileno(), 8192)
                except BlockingIOError:
                    stop.wait(0.01)
                    continue
                if not chunk:
                    eof = True
                    break
                prefix = chunk[: max(0, limit - len(buffers[index]))]
                retained = retention.take(prefix)
                buffers[index].extend(retained)
                truncated[index] |= len(retained) < len(chunk)
        except (OSError, ValueError):
            read_failed[index] = True
        finally:
            truncated[index] |= not eof
            drain_stopped[index] = not eof
            try:
                stream.close()
            except OSError:
                read_failed[index] = True

    try:
        # Defer SIGINT until Popen has returned an owned process handle.
        with _defer_interrupts() as starting_interrupt:
            try:
                process = subprocess.Popen(
                    argv,
                    cwd=root,
                    env=environment,
                    shell=False,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
                    stderr=subprocess.PIPE if capture else subprocess.DEVNULL,
                    start_new_session=os.name == "posix",
                )
                streams = [
                    stream for stream in (process.stdout, process.stderr) if stream is not None
                ]
            except FileNotFoundError:
                launch_error = "executable_not_found"
            except (OSError, ValueError):
                launch_error = "process_start_failed"
        if starting_interrupt[0]:
            raise KeyboardInterrupt
        if process is None:
            return ProcessResult("error", None, error_code=launch_error)
        if capture:
            with _defer_interrupts() as worker_interrupt:
                for index, stream in enumerate(streams):
                    os.set_blocking(stream.fileno(), False)
                    thread = threading.Thread(target=drain, args=(stream, index), daemon=True)
                    thread.start()
                    threads.append(thread)
            if worker_interrupt[0]:
                raise KeyboardInterrupt
        code = _wait_owned(process, timeout)
        status = "passed" if code == 0 else "failed"
        _join_workers(threads, DRAIN_GRACE_SECONDS)
    except subprocess.TimeoutExpired:
        status = "timed_out"
    except KeyboardInterrupt:
        status = "cancelled"
    except OSError:
        status, error_code = "error", "process_io_failed"
    finally:
        if process is not None:
            cleanup_errors, interrupted = _cleanup(process, threads, streams, stop)
            if interrupted:
                status = "cancelled"
    if any(read_failed):
        cleanup_errors += ("output_read_failed",)
    if any(drain_stopped):
        cleanup_errors += ("output_stream_not_closed",)
    if cleanup_errors and status == "passed":
        status, error_code = "error", "process_cleanup_failed"
    stdout, stdout_errors = _decode_output(buffers[0], encoding) if capture else (None, False)
    stderr, stderr_errors = _decode_output(buffers[1], encoding) if capture else (None, False)
    return ProcessResult(
        status,
        process.returncode if process is not None else None,
        stdout,
        stderr,
        any(truncated),
        error_code,
        cleanup_errors,
        decoding_errors=stdout_errors or stderr_errors,
    )
