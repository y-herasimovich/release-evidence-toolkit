"""Fault-inject PID reuse without ever terminating a real unrelated process."""

import ctypes
import json
import runpy
import subprocess
import threading
from pathlib import Path

import pytest


def test_console_fixture_never_terminates_a_reused_numeric_pid(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Guard:
        running = True

    guard = Guard()

    class Function:
        def __init__(self, function):
            self.function = function

        def __call__(self, *args):
            return self.function(*args)

    class Kernel:
        OpenProcess = Function(lambda *args: guard)
        WaitForSingleObject = Function(lambda *args: 258 if guard.running else 0)
        TerminateProcess = Function(lambda *args: setattr(guard, "running", False))
        CloseHandle = Function(lambda *args: 1)
        GenerateConsoleCtrlEvent = Function(lambda *args: 1)

    class OwnedProcess:
        returncode = 130

        def poll(self):
            return self.returncode

        def communicate(self, **kwargs):
            return b"Release status: CANCELLED", b""

        def kill(self):
            self.returncode = 1

    monkeypatch.setattr(ctypes, "WinDLL", lambda *args, **kwargs: Kernel(), raising=False)
    monkeypatch.setattr(subprocess, "Popen", lambda *args, **kwargs: OwnedProcess())
    monkeypatch.setattr("signal.signal", lambda *args: None)
    for name in ["ready.pid", "command.ready", "ret-waiting.ready"]:
        (tmp_path / name).write_text("100", encoding="ascii")
    evidence = tmp_path / ".ret/evidence/run-fixture"
    evidence.mkdir(parents=True)
    (evidence / "evidence.json").write_text(json.dumps({"status": "cancelled"}), encoding="utf-8")
    helper = runpy.run_path(str(Path(__file__).parents[1] / "helpers/windows_console.py"))
    stop = threading.Event()

    def cooperative_payload():
        for _ in range(100):
            if (tmp_path / "stop.release").exists():
                (tmp_path / "command.stopped").touch()
                break
            if stop.wait(0.01):
                break

    worker = threading.Thread(target=cooperative_payload)
    worker.start()
    try:
        assert helper["main"](tmp_path, "wait") == 0
        assert guard.running, (
            "Cleanup resolved an exited payload's numeric PID to a different process"
        )
        assert (tmp_path / "stop.release").exists()
    finally:
        stop.set()
        worker.join(timeout=2)
    assert not worker.is_alive()
