"""Real Windows console events, scoped away from the test runner and other apps."""

import json
import runpy
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows dedicated-console APIs")


@pytest.mark.parametrize("phase", ["wait", "drain"])
def test_real_windows_ctrl_c_is_prompt_and_preserves_cancelled_evidence(
    tmp_path: Path, phase: str
) -> None:
    helper = Path(__file__).parents[1] / "helpers/windows_console.py"
    program = runpy.run_path(str(helper))["fixture_program"](phase)
    config = {
        "schema_version": 1,
        "project": {"name": "synthetic-console", "version": "0.1.0"},
        "checks": [
            {
                "id": "cancel",
                "type": "command",
                "command": [sys.executable, "-c", program],
                "timeout_seconds": 8,
                "capture_output": True,
            }
        ],
        "artifacts": [],
    }
    (tmp_path / "release.yaml").write_text(yaml.safe_dump(config), encoding="utf-8")
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 0
    result = subprocess.run(
        [sys.executable, str(helper), str(tmp_path), phase],
        cwd=tmp_path,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NEW_CONSOLE,
        startupinfo=startup,
        timeout=35,
    )
    observation = json.loads((tmp_path / "console-result.json").read_text(encoding="utf-8"))
    assert result.returncode == 0, observation
    assert observation["event_sent"] and observation["exit_code"] == 130
    assert observation["cancelled_output"] and observation["no_traceback"]
    assert observation["evidence_status"] == "cancelled"
    assert observation["phase_observed"]
    assert observation["release_requested"]
    if phase == "drain":
        assert observation["cooperative_release_observed"]
    assert observation["seconds_after_event"] < 4, (
        "Cancellation waited for the eight-second timeout"
    )
