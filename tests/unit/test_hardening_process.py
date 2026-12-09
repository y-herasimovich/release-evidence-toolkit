import os
import signal
import subprocess
import sys
from pathlib import Path

import pytest

from ret.execution.capture import CaptureBudget
from ret.execution.process import run_process


def test_combined_stream_budget_does_not_stop_pipe_draining(tmp_path: Path) -> None:
    budget = CaptureBudget(1000)
    result = run_process(
        [
            sys.executable,
            "-c",
            "import sys; sys.stdout.write('a'*500000); sys.stderr.write('b'*500000)",
        ],
        tmp_path,
        5,
        capture=True,
        limit=500000,
        budget=budget,
    )
    assert result.status == "passed" and result.exit_code == 0
    assert len(result.stdout) + len(result.stderr) == 1000
    assert result.truncated
    following = run_process(
        [sys.executable, "-c", "print('synthetic')"], tmp_path, 5, capture=True, budget=budget
    )
    assert following.status == "passed" and following.stdout == ""
    assert following.truncated


def test_owned_cleanup_preserves_unrelated_process_and_signal_handler(tmp_path: Path) -> None:
    unrelated = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    previous = signal.getsignal(signal.SIGINT)
    try:
        assert (
            run_process([sys.executable, "-c", "print('synthetic')"], tmp_path, 5).status
            == "passed"
        )
        assert unrelated.poll() is None
        assert signal.getsignal(signal.SIGINT) is previous
    finally:
        unrelated.kill()
        unrelated.wait(timeout=5)


def test_unexpected_wait_defect_still_reaps_owned_child(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    original = subprocess.Popen.wait
    owned = []

    def fail_once(self, *args, **kwargs):
        if not owned:
            owned.append(self)
            raise RuntimeError("synthetic wait defect")
        return original(self, *args, **kwargs)

    monkeypatch.setattr(subprocess.Popen, "wait", fail_once)
    with pytest.raises(RuntimeError, match="wait defect"):
        run_process([sys.executable, "-c", "import time; time.sleep(30)"], tmp_path, 5)
    assert owned[0].returncode is not None


@pytest.mark.skipif(os.name != "posix", reason="POSIX process-group failure injection")
def test_cleanup_failure_does_not_replace_original_timeout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Process:
        pid = 123456789
        returncode = None
        stdout = stderr = None

        def wait(self, timeout=None):
            raise subprocess.TimeoutExpired("synthetic", timeout)

    def denied(*args):
        raise PermissionError("synthetic termination failure")

    monkeypatch.setattr(subprocess, "Popen", lambda *args, **kwargs: Process())
    monkeypatch.setattr(os, "killpg", denied)
    result = run_process(["synthetic"], tmp_path, 1)
    assert result.status == "timed_out"
    assert result.cleanup_errors == ("process_termination_failed", "child_reap_timeout")


@pytest.mark.skipif(os.name != "posix", reason="POSIX escaped-session limitation")
def test_escaped_pipe_owner_is_reported_without_leaking_workers(tmp_path: Path) -> None:
    import threading

    baseline = set(threading.enumerate())
    marker = tmp_path / "escaped.pid"
    code = (
        "import subprocess,sys; from pathlib import Path; "
        "p=subprocess.Popen([sys.executable,'-c','import time; time.sleep(30)'],"
        "start_new_session=True); "
        "Path('escaped.pid').write_text(str(p.pid))"
    )
    try:
        result = run_process([sys.executable, "-c", code], tmp_path, 5, capture=True)
        assert result.status == "error"
        assert "output_stream_not_closed" in result.cleanup_errors
        assert set(threading.enumerate()) == baseline
        os.kill(
            int(marker.read_text()), 0
        )  # Escaped session is deliberately outside RET ownership.
    finally:
        if marker.exists():
            from contextlib import suppress

            with suppress(ProcessLookupError):
                os.kill(int(marker.read_text()), signal.SIGKILL)
