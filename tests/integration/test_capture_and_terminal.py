import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from ret.cli import app
from ret.domain.limits import MAX_RUN_CAPTURE_BYTES
from ret.verification import verify_bundle


@pytest.mark.parametrize("control_bytes", [False, True])
def test_run_budget_preserves_outcomes_and_publishes_evidence(
    project: Path, control_bytes: bool
) -> None:
    path = project / "release.yaml"
    config = yaml.safe_load(path.read_text(encoding="utf-8"))
    if control_bytes:
        program = "import sys; sys.stdout.buffer.write(bytes(1048576))"
    else:
        program = (
            "import sys; sys.stdout.buffer.write(b'a'*1048576); "
            "sys.stderr.buffer.write(b'b'*1048576)"
        )
    count = 6 if control_bytes else 16
    config["checks"] = [
        {
            "id": f"capture-{n}",
            "type": "command",
            "command": [sys.executable, "-c", program],
            "capture_output": True,
            "max_output_bytes": 1048576,
        }
        for n in range(count)
    ]
    path.write_text(yaml.safe_dump(config), encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "ret", "run", "-c", str(path)],
        cwd=project,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    bundle = next((project / ".ret/evidence").glob("run-*"))
    evidence = verify_bundle(bundle, project)
    assert len(evidence.checks) == count and all(
        c.status == "passed" and c.exit_code == 0 for c in evidence.checks
    )
    retained = sum(
        len((c.stdout or "").encode()) + len((c.stderr or "").encode()) for c in evidence.checks
    )
    assert retained == MAX_RUN_CAPTURE_BYTES
    assert evidence.checks[-1].output_truncated
    assert "truncated" in evidence.checks[-1].summary.lower()
    assert evidence.checks[-1].stdout == evidence.checks[-1].stderr == ""
    assert (bundle / "evidence.json").stat().st_size < 13 * 1024 * 1024
    assert not list(bundle.parent.glob(".pending-*"))


def test_capture_exhaustion_preserves_failure_and_dependency_skip(project: Path) -> None:
    config = yaml.safe_load((project / "release.yaml").read_text(encoding="utf-8"))
    config["checks"] = [
        {
            "id": "fill",
            "type": "command",
            "command": [
                sys.executable,
                "-c",
                "import sys; sys.stdout.write('a'*1048576); sys.stderr.write('b'*1048576)",
            ],
            "capture_output": True,
            "max_output_bytes": 1048576,
        },
        {
            "id": "failure",
            "type": "command",
            "command": [
                sys.executable,
                "-c",
                "print('synthetic discarded output'); raise SystemExit(7)",
            ],
            "capture_output": True,
        },
        {"id": "dependent", "type": "required-file", "path": "LICENSE", "depends_on": ["failure"]},
    ]
    (project / "release.yaml").write_text(yaml.safe_dump(config), encoding="utf-8")
    result = CliRunner().invoke(app, ["run", "-c", str(project / "release.yaml")])
    assert result.exit_code == 1
    data = json.loads(
        next((project / ".ret/evidence").glob("run-*/evidence.json")).read_text(encoding="utf-8")
    )
    assert [check["status"] for check in data["checks"]] == ["passed", "failed", "skipped"]
    assert data["checks"][1]["exit_code"] == 7
    assert data["checks"][1]["output_truncated"]


def test_unicode_command_output_roundtrips_without_loss(project: Path) -> None:
    expected = "Zażółć gęślą jaźń 🙂 漢字"
    config = yaml.safe_load((project / "release.yaml").read_text(encoding="utf-8"))
    config["checks"] = [
        {
            "id": "unicode",
            "type": "command",
            "command": [sys.executable, "-c", f"print({expected!r},end='')"],
            "capture_output": True,
        }
    ]
    (project / "release.yaml").write_text(yaml.safe_dump(config), encoding="utf-8")
    result = CliRunner().invoke(app, ["run", "-c", str(project / "release.yaml")])
    assert result.exit_code == 0
    data = json.loads(
        next((project / ".ret/evidence").glob("run-*/evidence.json")).read_text(encoding="utf-8")
    )
    assert data["checks"][0]["stdout"] == expected
    assert not data["checks"][0]["output_truncated"]


@pytest.mark.parametrize("format", ["markdown", "json"])
def test_report_controls_are_visible_and_json_is_faithful(
    project: Path, bundle: Path, format: str
) -> None:
    payload = (
        "Zażółć 🙂 *bold* <tag> "
        + "".join(chr(n) for n in (*range(32), *range(127, 160)))
        + "[2J]0;synthetic"
    )
    path = bundle / "evidence.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["project"]["name"] = payload
    data["checks"][0]["summary"] = payload
    data["checks"][0]["stdout"] = payload
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    before = {p.name: p.read_bytes() for p in bundle.iterdir()}
    result = subprocess.run(
        [sys.executable, "-m", "ret", "report", str(bundle), "--format", format],
        cwd=project,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=10,
    )
    assert result.returncode == 0, result.stderr
    assert all(not (ord(c) < 32 or 127 <= ord(c) <= 159) or c == "\n" for c in result.stdout)
    assert "Zażółć 🙂" in result.stdout
    if format == "json":
        assert json.loads(result.stdout) == data
    else:
        assert "\\x1b" in result.stdout and "\\x9b" in result.stdout
        assert "\\*bold\\*" in result.stdout and "\\<tag\\>" in result.stdout
    assert {p.name: p.read_bytes() for p in bundle.iterdir()} == before


def test_reporting_starts_no_commands_and_leaves_bundle_unchanged(
    bundle: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    before = {p.name: p.read_bytes() for p in bundle.iterdir()}

    def forbidden(*args, **kwargs):
        pytest.fail("Reporting must never execute commands.")

    monkeypatch.setattr(subprocess, "Popen", forbidden)
    assert CliRunner().invoke(app, ["report", str(bundle)]).exit_code == 0
    assert {p.name: p.read_bytes() for p in bundle.iterdir()} == before
