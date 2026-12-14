import json
import os
import signal
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from ret.cli import app


@pytest.mark.parametrize(
    ("target", "interrupt", "expected_code", "expected_checks"),
    [
        ("valid", True, 130, ["cancelled", "skipped"]),
        ("missing", True, 130, ["cancelled", "skipped"]),
        ("unlaunchable", True, 130, ["cancelled", "skipped"]),
        ("missing", False, 3, ["error", "passed"]),
        ("unlaunchable", False, 3, ["error", "passed"]),
    ],
)
def test_startup_interrupt_takes_priority_over_native_launch_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    target: str,
    interrupt: bool,
    expected_code: int,
    expected_checks: list[str],
) -> None:
    if target == "valid":
        command = [sys.executable, "-c", "import time; time.sleep(10)"]
    else:
        executable = tmp_path / "synthetic-program.exe"
        if target == "unlaunchable":
            executable.write_text("synthetic regular file\n", encoding="utf-8")
            executable.chmod(0o644)
        command = [str(executable)]
    marker = tmp_path / "later-marker"
    config = tmp_path / "release.yaml"
    config.write_text(
        yaml.safe_dump(
            {
                "schema_version": 1,
                "project": {"name": "synthetic", "version": "1"},
                "checks": [
                    {"id": "launch", "type": "command", "command": command},
                    {
                        "id": "later",
                        "type": "command",
                        "command": [
                            sys.executable,
                            "-c",
                            "from pathlib import Path; Path('later-marker').touch()",
                        ],
                    },
                ],
            }
        ),
        encoding="utf-8",
    )
    popen = subprocess.Popen
    native_errors = []
    children = []
    calls = 0

    def observe_launch(argv, *args, **kwargs):
        nonlocal calls
        if argv != command:
            return popen(argv, *args, **kwargs)
        calls += 1
        if interrupt:
            if os.name == "posix":
                # Deliver real SIGINT to this process while RET's handler is installed.
                os.kill(os.getpid(), signal.SIGINT)
            else:
                # Windows exercises the shared deferral path and the actual OS launch.
                handler = signal.getsignal(signal.SIGINT)
                assert callable(handler) and handler is not signal.default_int_handler
                handler(signal.SIGINT, None)
        try:
            child = popen(argv, *args, **kwargs)
        except OSError as exc:
            native_errors.append(type(exc))
            raise
        children.append(child)
        return child

    monkeypatch.setattr(subprocess, "Popen", observe_launch)
    result = CliRunner().invoke(app, ["run", "--config", str(config)])
    assert calls == 1
    if target == "valid":
        assert len(children) == 1 and children[0].poll() is not None
    else:
        expected = (
            FileNotFoundError
            if target == "missing"
            else PermissionError
            if os.name == "posix"
            else OSError
        )
        assert len(native_errors) == 1 and issubclass(native_errors[0], expected)
    assert result.exit_code == expected_code, result.output
    evidence = json.loads(
        next((tmp_path / ".ret/evidence").glob("run-*/evidence.json")).read_text(encoding="utf-8")
    )
    assert evidence["status"] == ("cancelled" if interrupt else "error")
    assert [check["status"] for check in evidence["checks"]] == expected_checks
    assert marker.exists() is (not interrupt)
    if not interrupt:
        expected_error = "executable_not_found" if target == "missing" else "process_start_failed"
        assert evidence["checks"][0]["error"]["code"] == expected_error
