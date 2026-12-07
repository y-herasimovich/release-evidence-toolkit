"""Launch without a shell; drain streams with fixed memory and terminate on timeout."""

import os
import shutil
import signal
import subprocess
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

from ret.domain.models import Status

# Do not inherit application tokens, Python injection variables or Git configuration overrides.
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


@dataclass(frozen=True)
class ProcessResult:
    status: Status
    exit_code: int | None
    stdout: str | None = None
    stderr: str | None = None
    truncated: bool = False
    error_code: str | None = None


def run_process(
    argv: list[str], root: Path, timeout: int, *, capture: bool = False, limit: int = 65536
) -> ProcessResult:
    # Windows may dispatch .bat/.cmd through a shell even with shell=False.
    if os.name == "nt":
        resolved = shutil.which(argv[0], path=str(root) + os.pathsep + os.environ.get("PATH", ""))
        if Path(resolved or argv[0]).suffix.lower() in {".bat", ".cmd"}:
            return ProcessResult("error", None, error_code="batch_file_unsupported")
    environment = {key: os.environ[key] for key in ENVIRONMENT_KEYS if key in os.environ}
    buffers = [bytearray(), bytearray()]
    truncated = [False, False]

    def drain(stream: BinaryIO, index: int) -> None:
        try:
            while chunk := stream.read(8192):
                remaining = limit - len(buffers[index])
                buffers[index].extend(chunk[:remaining])
                if len(chunk) > remaining:
                    truncated[index] = True
        except (OSError, ValueError):
            truncated[index] = True
        finally:
            stream.close()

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
    except FileNotFoundError:
        return ProcessResult("error", None, error_code="executable_not_found")
    except (OSError, ValueError):
        return ProcessResult("error", None, error_code="process_start_failed")

    threads: list[threading.Thread] = []
    if capture:
        for index, stream in enumerate((process.stdout, process.stderr)):
            assert stream is not None
            thread = threading.Thread(target=drain, args=(stream, index), daemon=True)
            thread.start()
            threads.append(thread)

    def terminate() -> None:
        try:
            if os.name == "posix":
                os.killpg(process.pid, signal.SIGKILL)
            else:
                process.kill()
        except ProcessLookupError:
            pass
        process.wait()

    status: Status
    try:
        code = process.wait(timeout=timeout)
        status = "passed" if code == 0 else "failed"
    except subprocess.TimeoutExpired:
        terminate()
        status = "timed_out"
    except KeyboardInterrupt:
        terminate()
        status = "cancelled"
    # A descendant retaining stdout after its parent exits must not hang RET.
    for thread in threads:
        thread.join(timeout=1)
    if any(thread.is_alive() for thread in threads):
        terminate()
        for thread in threads:
            thread.join(timeout=1)
        if any(thread.is_alive() for thread in threads):
            return ProcessResult("error", process.returncode, error_code="output_stream_not_closed")
    return ProcessResult(
        status,
        process.returncode,
        buffers[0].decode("utf-8", errors="replace") if capture else None,
        buffers[1].decode("utf-8", errors="replace") if capture else None,
        any(truncated),
    )
