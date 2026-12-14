import json
import os
import signal
import subprocess
import sys
import time
from contextlib import suppress
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from ret.cli import app


def invoke(project: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "ret", *args],
        cwd=project,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=15,
    )


def cancel_cli(project: Path) -> subprocess.CompletedProcess[str]:
    args = [sys.executable, "-m", "ret", "run"]
    process = subprocess.Popen(
        args,
        cwd=project,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    )
    marker = project / "waiting.pid"
    try:
        deadline = time.monotonic() + 5
        while not marker.exists() and time.monotonic() < deadline:
            time.sleep(0.005)
        assert marker.exists(), "Synthetic command did not start."
        process.send_signal(signal.SIGINT)
        stdout, stderr = process.communicate(timeout=6)
        return subprocess.CompletedProcess(args, process.returncode, stdout, stderr)
    finally:
        if marker.exists():
            with suppress(ProcessLookupError):
                os.killpg(int(marker.read_text()), signal.SIGKILL)
        if process.poll() is None:
            process.kill()
        process.communicate(timeout=5)


@pytest.mark.parametrize("command", ["validate", "run"])
@pytest.mark.parametrize(
    "scalar",
    [
        "!!int synthetic-private-value",
        "9" * 5000,
        "!!float synthetic-private-value",
        "!!timestamp synthetic-private-value",
        "!!timestamp 2026-99-99",
        "!!bool synthetic-private-value",
    ],
)
def test_yaml_scalar_errors_are_sanitized_configuration_errors(
    project: Path, command: str, scalar: str
) -> None:
    (project / "release.yaml").write_text("schema_version: " + scalar + "\n", encoding="utf-8")
    result = invoke(project, command)
    assert result.returncode == 2
    assert "Error:" in result.stderr and "scalar" in result.stderr.lower()
    assert not result.stdout
    assert "Traceback" not in result.stderr
    assert "synthetic-private-value" not in result.stderr
    assert str(project) not in result.stderr
    assert not (project / ".ret").exists()


@pytest.mark.parametrize("command", ["validate", "run"])
@pytest.mark.parametrize(
    "scalar",
    ['!!int ""', '!!float "_"', r'"\U00110000"'],
    ids=["empty-int", "underscores-float", "unicode-out-of-range"],
)
def test_malformed_yaml_edge_exceptions_exit_with_safe_configuration_error(
    project: Path, command: str, scalar: str
) -> None:
    config = yaml.safe_dump(
        {
            "project": {"name": "synthetic", "version": "1"},
            "checks": [
                {
                    "id": "sentinel",
                    "type": "command",
                    "command": [
                        sys.executable,
                        "-c",
                        "from pathlib import Path; Path('ran').touch()",
                    ],
                }
            ],
        }
    )
    path = project / "release.yaml"
    path.write_text(f"schema_version: {scalar}\n{config}", encoding="utf-8")
    result = invoke(project, command)
    assert result.returncode == 2, (
        f"Expected exit 2, received {result.returncode}. "
        f"Traceback present: {'Traceback' in result.stderr}"
    )
    assert "Error:" in result.stderr and "YAML" in result.stderr
    assert "Traceback" not in result.stderr and scalar not in result.stderr
    assert (
        str(project) not in result.stderr and str(Path(sys.executable).parent) not in result.stderr
    )
    assert not result.stdout
    assert not (project / ".ret").exists()
    assert not (project / "ran").exists()


@pytest.mark.parametrize("command", ["validate", "run"])
@pytest.mark.parametrize(("case", "expected"), [("malformed", 2), ("schema", 2), ("valid", 0)])
def test_validate_and_run_input_contract(
    project: Path, command: str, case: str, expected: int
) -> None:
    path = project / "release.yaml"
    if case == "malformed":
        path.write_text("checks: [")
    elif case == "schema":
        config = yaml.safe_load(path.read_text())
        config["schema_version"] = 99
        path.write_text(yaml.safe_dump(config))
    result = invoke(project, command)
    assert result.returncode == expected
    assert "Traceback" not in result.stderr and str(project) not in result.stderr
    if expected == 2:
        assert "Error:" in result.stderr and not (project / ".ret").exists()


def test_cli_validation_does_not_execute_an_absolute_marker_command(project: Path) -> None:
    marker = project / "MUST_NOT_EXIST"
    config = yaml.safe_load((project / "release.yaml").read_text())
    config["checks"] = [
        {
            "id": "no-execution",
            "type": "command",
            "command": [
                sys.executable,
                "-c",
                f"from pathlib import Path; Path({str(marker)!r}).touch()",
            ],
        }
    ]
    (project / "release.yaml").write_text(yaml.safe_dump(config))
    assert invoke(project, "validate").returncode == 0
    assert not marker.exists() and not (project / ".ret").exists()


@pytest.mark.parametrize("command", ["validate", "run"])
def test_unknown_check_type_does_not_echo_its_scalar_value(project: Path, command: str) -> None:
    config = yaml.safe_load((project / "release.yaml").read_text())
    config["checks"][0]["type"] = "synthetic-private-type-value"
    (project / "release.yaml").write_text(yaml.safe_dump(config))
    result = invoke(project, command)
    assert result.returncode == 2 and "unknown check type" in result.stderr
    assert "synthetic-private-type-value" not in result.stderr


@pytest.mark.parametrize(
    ("case", "code", "category"),
    [
        ("success", 0, "PASSED"),
        ("check-failed", 1, "FAILED"),
        ("invalid-config", 2, "Error:"),
        ("invalid-usage", 2, "Error"),
        ("missing-executable", 3, "ERROR"),
        ("missing-bundle", 4, "Error:"),
        pytest.param(
            "cancelled",
            130,
            "CANCELLED",
            marks=pytest.mark.skipif(os.name != "posix", reason="POSIX SIGINT exit contract"),
        ),
    ],
)
def test_cli_exit_contract_matrix(project: Path, case: str, code: int, category: str) -> None:
    path = project / "release.yaml"
    config = yaml.safe_load(path.read_text())
    args = ["run"]
    if case == "check-failed":
        config["checks"][0]["path"] = "missing"
    elif case == "invalid-config":
        config["schema_version"] = 99
    elif case == "missing-executable":
        config["checks"] = [
            {"id": "command", "type": "command", "command": ["ret-synthetic-nonexistent-98b7"]}
        ]
    elif case == "invalid-usage":
        args = ["report", "--format", "html"]
    elif case == "missing-bundle":
        args = ["verify", "missing", "--root", "."]
    elif case == "cancelled":
        program = (
            "import os,time; from pathlib import Path; "
            "Path('waiting.pid').write_text(str(os.getpid())); time.sleep(30)"
        )
        config["checks"] = [
            {"id": "cancel", "type": "command", "command": [sys.executable, "-c", program]}
        ]
    path.write_text(yaml.safe_dump(config))
    result = cancel_cli(project) if case == "cancelled" else invoke(project, *args)
    assert result.returncode == code
    assert category in result.stdout + result.stderr
    assert "Traceback" not in result.stderr
    assert str(project) not in result.stdout + result.stderr
    if code in {0, 1, 3, 130}:
        data = json.loads(next((project / ".ret/evidence").glob("run-*/evidence.json")).read_text())
        assert data["status"] == {0: "passed", 1: "failed", 3: "error", 130: "cancelled"}[code]
        assert result.stderr == ""
    else:
        assert not (project / ".ret").exists()


@pytest.mark.parametrize("root_kind", ["too-long", "missing", "file"])
def test_verification_root_failures_are_read_only_and_sanitized(
    project: Path, bundle: Path, root_kind: str
) -> None:
    before = {p.name: p.read_bytes() for p in bundle.iterdir()}
    root = {
        "too-long": project / ("x" * 300),
        "missing": project / "absent",
        "file": project / "VERSION",
    }[root_kind]
    result = invoke(project, "verify", str(bundle), "--root", str(root))
    assert result.returncode == 4
    assert "Error:" in result.stderr and "Traceback" not in result.stderr
    assert str(project) not in result.stdout + result.stderr
    assert {p.name: p.read_bytes() for p in bundle.iterdir()} == before


@pytest.mark.parametrize("operation", ["resolve", "stat", "open", "iterdir"])
def test_permission_failures_are_translated_at_filesystem_boundaries(
    project: Path, bundle: Path, monkeypatch: pytest.MonkeyPatch, operation: str
) -> None:
    before = {p.name: p.read_bytes() for p in bundle.iterdir()}
    target = (
        project
        if operation == "resolve"
        else (project / "dist" if operation == "iterdir" else project / "dist/sample.txt")
    )
    original = getattr(Path, operation)

    def denied(self, *args, **kwargs):
        if self == target:
            raise PermissionError(f"synthetic-private-path:{project}")
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, operation, denied)
    args = (
        ["run", "-c", str(project / "release.yaml")]
        if operation == "iterdir"
        else ["verify", str(bundle), "--root", str(project)]
    )
    result = CliRunner().invoke(app, args)
    assert result.exit_code == (3 if operation == "iterdir" else 4), result.output
    assert "Traceback" not in result.output
    assert "synthetic-private-path" not in result.output and str(project) not in result.output
    assert {p.name: p.read_bytes() for p in bundle.iterdir()} == before


@pytest.mark.parametrize("command", ["verify", "report"])
def test_invalid_bundle_path_has_no_traceback_or_absolute_path(project: Path, command: str) -> None:
    args = [command, str(project / ("x" * 300))]
    if command == "verify":
        args += ["--root", str(project)]
    result = invoke(project, *args)
    assert result.returncode == 4
    assert "Traceback" not in result.stderr and str(project) not in result.stderr
