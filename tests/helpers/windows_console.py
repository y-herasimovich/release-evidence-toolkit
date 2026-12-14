"""Owned hidden-console Ctrl+C fixture with cooperative, bounded sleeper cleanup."""

import ctypes
import json
import signal
import subprocess
import sys
import time
from pathlib import Path


def fixture_program(phase: str) -> str:
    stop_loop = (
        "deadline=time.monotonic()+15\n"
        "while not Path('stop.release').exists() and time.monotonic()<deadline: time.sleep(.01)\n"
    )
    if phase == "wait":
        return (
            "import signal,time; from pathlib import Path; "
            "signal.signal(signal.SIGINT,signal.SIG_IGN); Path('command.ready').touch()\n"
            + stop_loop
            + "Path('command.stopped').touch()"
        )
    child = (
        "import signal,time; from pathlib import Path; "
        "signal.signal(signal.SIGINT,signal.SIG_IGN); Path('descendant.ready').touch()\n"
        + stop_loop
        + "Path('descendant.stopped').touch()"
    )
    return (
        "import subprocess,sys,time; from pathlib import Path; "
        f"subprocess.Popen([sys.executable,'-c',{child!r}]); deadline=time.monotonic()+8\n"
        "while not Path('descendant.ready').exists() and time.monotonic()<deadline:"
        " time.sleep(.005)\n"
        "assert Path('descendant.ready').exists(); Path('command.ready').touch()"
    )


def main(root: Path, phase: str) -> int:
    signal.signal(signal.SIGINT, lambda *_: None)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    wrapper = (
        "import sys; from pathlib import Path; from ret.cli import app; "
        "from ret.execution import process as execution\n"
        "original_wait=execution._wait_owned; original_join=execution._join_workers\n"
        "def wait(*args,**kwargs):\n Path('ret-waiting.ready').touch(); "
        "return original_wait(*args,**kwargs)\n"
        "def join(threads,seconds):\n"
        " if seconds==execution.DRAIN_GRACE_SECONDS: Path('ret-draining.ready').touch()\n"
        " return original_join(threads,seconds)\n"
        "execution._wait_owned=wait; execution._join_workers=join; sys.argv=['ret','run']; app()"
    )
    process = subprocess.Popen(
        [sys.executable, "-c", wrapper], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE
    )
    observation: dict[str, object] = {"phase": phase}
    try:
        deadline = time.monotonic() + 10
        phase_marker = root / ("ret-draining.ready" if phase == "drain" else "ret-waiting.ready")
        while (
            not (root / "command.ready").exists() or not phase_marker.exists()
        ) and time.monotonic() < deadline:
            if process.poll() is not None:
                break
            time.sleep(0.005)
        if not (root / "command.ready").exists() or not phase_marker.exists():
            raise RuntimeError("Synthetic RET lifecycle phase did not become ready")
        observation["phase_observed"] = True
        start = time.monotonic()
        observation["event_sent"] = bool(kernel.GenerateConsoleCtrlEvent(0, 0))
        stdout, stderr = process.communicate(timeout=14)
        observation.update(
            exit_code=process.returncode,
            seconds_after_event=round(time.monotonic() - start, 3),
            cancelled_output=b"CANCELLED" in stdout,
            no_traceback=b"Traceback" not in stderr,
        )
        evidence = list((root / ".ret/evidence").glob("run-*/evidence.json"))
        if evidence:
            observation["evidence_status"] = json.loads(evidence[0].read_text(encoding="utf-8"))[
                "status"
            ]
    except Exception as error:
        observation["fixture_error_type"] = type(error).__name__
    finally:
        # Never reopen or terminate a numeric PID: it may have been recycled.
        # Only the owned Popen handle can be killed. Sleepers cooperate/self-exit.
        (root / "stop.release").touch()
        observation["release_requested"] = True
        if process.poll() is None:
            process.kill()
        stopped = root / ("descendant.stopped" if phase == "drain" else "command.stopped")
        deadline = time.monotonic() + (3 if phase == "drain" else 0.3)
        while not stopped.exists() and time.monotonic() < deadline:
            time.sleep(0.01)
        observation["cooperative_release_observed"] = stopped.exists()
        try:
            process.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            observation["fixture_cleanup_timeout"] = True
    (root / "console-result.json").write_text(json.dumps(observation, indent=2), encoding="utf-8")
    return 0 if observation.get("exit_code") == 130 else 1


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1]), sys.argv[2]))
