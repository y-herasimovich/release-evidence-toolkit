"""Real signals and independently observed process state; synthetic owned PIDs only."""

import json
import os
import signal
import subprocess
import sys
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager, suppress
from pathlib import Path

import pytest
import yaml

pytestmark = pytest.mark.skipif(os.name != "posix", reason="Real POSIX signals/process groups")


def wait_for(predicate: Callable[[], bool], seconds: float = 6) -> None:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(0.005)
    pytest.fail("Synthetic lifecycle condition did not occur before deadline.")


def running(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    # Orphan zombies have terminated; RET can reap its direct child, not grandchildren.
    if sys.platform == "linux":
        try:
            return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0] != "Z"
        except FileNotFoundError:
            return False
    state = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True)
    return bool(state.stdout.strip()) and not state.stdout.lstrip().startswith("Z")


@contextmanager
def owned_cli(
    project: Path, phase: str, *, exit_code: int = 0, repeated: bool = False
) -> Iterator[subprocess.Popen[str]]:
    child = "import time; time.sleep(30)"
    parent = (
        "import os,subprocess,sys,time; from pathlib import Path; "
        f"p=subprocess.Popen([sys.executable,'-c',{child!r}]); "
        "Path('child.pid').write_text(str(p.pid)); "
        "Path('parent.pid').write_text(str(os.getpid())); "
    )
    if phase == "output":
        parent += (
            "\nwhile True:\n sys.stdout.write('synthetic'*1024); "
            "sys.stdout.flush(); time.sleep(.01)"
        )
    elif phase == "wait":
        parent += "time.sleep(30)"
    else:
        parent += f"sys.exit({exit_code})"
    config = {
        "schema_version": 1,
        "project": {"name": "synthetic-signals", "version": "0.1.0"},
        "checks": [
            {
                "id": "process",
                "type": "command",
                "command": [sys.executable, "-c", parent],
                "timeout_seconds": 1 if phase == "output" else 10,
                "capture_output": True,
                "max_output_bytes": 1024,
            }
        ],
    }
    (project / "release.yaml").write_text(yaml.safe_dump(config), encoding="utf-8")
    wrapper = "import sys; from ret.cli import app; "
    if phase == "startup":
        wrapper += (
            "import subprocess,time; from pathlib import Path; original_spawn=subprocess.Popen\n"
            "def observed_spawn(*args,**kwargs):\n p=original_spawn(*args,**kwargs); "
            "Path('startup.ready').touch(); time.sleep(.2); return p\n"
            "subprocess.Popen=observed_spawn\n"
        )
    if phase == "finalize":
        wrapper += (
            "import time; from pathlib import Path; original_write=Path.write_text\n"
            "def observed_write(self,*args,**kwargs):\n"
            " if self.name=='evidence.json':\n"
            "  original_write(Path('publishing.ready'),'ready'); time.sleep(.2)\n"
            " return original_write(self,*args,**kwargs)\n"
            "Path.write_text=observed_write\n"
        )
    if repeated:
        # A controlled delay makes a second real SIGINT land during cleanup, not after exit.
        wrapper += (
            "import os,time; from pathlib import Path; original=os.killpg\n"
            "def observed_killpg(pid,sig):\n original(pid,sig); "
            "Path('cleanup.started').touch(); time.sleep(.15)\n"
            "os.killpg=observed_killpg\n"
        )
    wrapper += "sys.argv=['ret','run']; app()"
    process = subprocess.Popen(
        [sys.executable, "-c", wrapper],
        cwd=project,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        wait_for(lambda: (project / "parent.pid").exists() or process.poll() is not None)
        assert (project / "parent.pid").exists(), process.communicate(timeout=2)
        yield process
    finally:
        parent_file = project / "parent.pid"
        if parent_file.exists():
            with suppress(ProcessLookupError):
                os.killpg(int(parent_file.read_text()), signal.SIGKILL)
        if process.poll() is None:
            process.kill()
        process.communicate(timeout=5)


@pytest.mark.parametrize(
    ("phase", "repeated"), [("wait", False), ("drain", False), ("drain", True)]
)
def test_real_sigint_terminates_owned_descendants(
    tmp_path: Path, phase: str, repeated: bool
) -> None:
    with owned_cli(tmp_path, phase, repeated=repeated) as process:
        if phase == "drain":
            wait_for(lambda: not running(int((tmp_path / "parent.pid").read_text())))
        process.send_signal(signal.SIGINT)
        if repeated:
            wait_for(lambda: (tmp_path / "cleanup.started").exists())
            process.send_signal(signal.SIGINT)
        stdout, stderr = process.communicate(timeout=8)
        assert process.returncode == 130
        assert "CANCELLED" in stdout
        assert "Traceback" not in stderr
        assert str(tmp_path) not in stdout + stderr
        wait_for(lambda: not running(int((tmp_path / "child.pid").read_text())))
        bundle = next((tmp_path / ".ret/evidence").glob("run-*"))
        data = json.loads((bundle / "evidence.json").read_text())
        assert data["status"] == data["checks"][0]["status"] == "cancelled"


def test_timeout_with_output_reaps_parent_and_terminates_descendant(tmp_path: Path) -> None:
    with owned_cli(tmp_path, "output") as process:
        stdout, stderr = process.communicate(timeout=8)
        assert process.returncode == 1
        assert "FAILED" in stdout and "Traceback" not in stderr
        for name in ["parent.pid", "child.pid"]:
            wait_for(lambda name=name: not running(int((tmp_path / name).read_text())))
        data = json.loads(
            next((tmp_path / ".ret/evidence").glob("run-*/evidence.json")).read_text()
        )
        assert data["checks"][0]["status"] == "timed_out"
        assert data["checks"][0]["output_truncated"]


@pytest.mark.parametrize("exit_code", [0, 7])
def test_parent_exit_with_retained_pipe_preserves_outcome_and_cleans_child(
    tmp_path: Path, exit_code: int
) -> None:
    with owned_cli(tmp_path, "drain", exit_code=exit_code) as process:
        _, stderr = process.communicate(timeout=8)
        assert process.returncode == (0 if exit_code == 0 else 1)
        assert "Traceback" not in stderr
        wait_for(lambda: not running(int((tmp_path / "child.pid").read_text())))
        data = json.loads(
            next((tmp_path / ".ret/evidence").glob("run-*/evidence.json")).read_text()
        )
        assert data["checks"][0]["exit_code"] == exit_code


def test_sigint_during_startup_acquires_handle_before_cleanup(tmp_path: Path) -> None:
    with owned_cli(tmp_path, "startup") as process:
        wait_for(lambda: (tmp_path / "startup.ready").exists())
        process.send_signal(signal.SIGINT)
        _, stderr = process.communicate(timeout=8)
        assert process.returncode == 130 and "Traceback" not in stderr
        wait_for(lambda: not running(int((tmp_path / "child.pid").read_text())))


def test_sigint_during_publication_leaves_no_partial_final_bundle(tmp_path: Path) -> None:
    with owned_cli(tmp_path, "finalize") as process:
        wait_for(lambda: (tmp_path / "publishing.ready").exists())
        process.send_signal(signal.SIGINT)
        _, stderr = process.communicate(timeout=8)
        assert process.returncode == 130 and "Traceback" not in stderr
        wait_for(lambda: not running(int((tmp_path / "child.pid").read_text())))
        assert not list((tmp_path / ".ret/evidence").iterdir())
