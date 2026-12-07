import json
import sys
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from ret.cli import app
from ret.evidence.bundle import load_evidence

runner = CliRunner()


def update_config(project: Path, changes: dict) -> None:
    path = project / "release.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    data.update(changes)
    path.write_text(yaml.safe_dump(data), encoding="utf-8")


def test_successful_run_verify_and_report(project: Path, bundle: Path) -> None:
    before = {path.name: path.read_bytes() for path in bundle.iterdir()}
    verified = runner.invoke(app, ["verify", str(bundle), "--root", str(project)])
    assert verified.exit_code == 0, verified.output
    assert "1 artifacts" in verified.output
    report = runner.invoke(app, ["report", str(bundle)])
    assert report.exit_code == 0
    assert "[PASSED] license" in report.output
    structured = runner.invoke(app, ["report", str(bundle), "--format", "json"])
    assert json.loads(structured.output)["status"] == "passed"
    assert {path.name: path.read_bytes() for path in bundle.iterdir()} == before
    assert str(project) not in before["evidence.json"].decode()


def test_init_refuses_overwrite_and_generated_example_validates(tmp_path: Path) -> None:
    path = tmp_path / "release.yaml"
    assert runner.invoke(app, ["init", "-c", str(path)]).exit_code == 0
    original = path.read_bytes()
    assert runner.invoke(app, ["init", "-c", str(path)]).exit_code == 2
    assert path.read_bytes() == original
    assert runner.invoke(app, ["validate", "-c", str(path)]).exit_code == 0


@pytest.mark.parametrize(
    ("command", "expected", "status"),
    [
        ([sys.executable, "-c", "raise SystemExit(8)"], 1, "failed"),
        (["ret-synthetic-nonexistent-executable-9d781"], 3, "error"),
        ([sys.executable, "-c", "import time; time.sleep(20)"], 1, "timed_out"),
    ],
)
def test_command_outcomes_and_dependency_skips(
    project: Path, command: list[str], expected: int, status: str
) -> None:
    update_config(
        project,
        {
            "checks": [
                {"id": "command", "type": "command", "command": command, "timeout_seconds": 1},
                {
                    "id": "dependent",
                    "type": "required-file",
                    "path": "LICENSE",
                    "depends_on": ["command"],
                },
                {"id": "independent", "type": "required-file", "path": "LICENSE"},
            ]
        },
    )
    result = runner.invoke(app, ["run", "-c", str(project / "release.yaml")])
    assert result.exit_code == expected, result.output
    evidence = load_evidence(next((project / ".ret/evidence").glob("run-*")))
    assert [check.status for check in evidence.checks] == [status, "skipped", "passed"]


def test_invalid_configuration_does_not_create_evidence(project: Path) -> None:
    update_config(project, {"schema_version": 99})
    assert runner.invoke(app, ["run", "-c", str(project / "release.yaml")]).exit_code == 2
    assert not (project / ".ret").exists()


@pytest.mark.parametrize("change", ["modify", "remove"])
def test_changed_artifacts_fail_verification(project: Path, bundle: Path, change: str) -> None:
    artifact = project / "dist/sample.txt"
    if change == "modify":
        artifact.write_text("modified synthetic artifact", encoding="utf-8")
    else:
        artifact.unlink()
    result = runner.invoke(app, ["verify", str(bundle), "--root", str(project)])
    assert result.exit_code == 4
    assert "sample.txt" in result.output


def test_missing_collection_artifact_records_operational_failure(project: Path) -> None:
    update_config(project, {"artifacts": ["missing/*"]})
    result = runner.invoke(app, ["run", "-c", str(project / "release.yaml")])
    assert result.exit_code == 3
    evidence = load_evidence(next((project / ".ret/evidence").glob("run-*")))
    assert evidence.status == "error"
    assert evidence.errors[0].code == "artifact_collection_error"


def test_repeated_runs_preserve_previous_bundles(project: Path, bundle: Path) -> None:
    before = (bundle / "evidence.json").read_bytes()
    assert runner.invoke(app, ["run", "-c", str(project / "release.yaml")]).exit_code == 0
    assert len(list((project / ".ret/evidence").glob("run-*"))) == 2
    assert (bundle / "evidence.json").read_bytes() == before


def test_report_refuses_overwrite_and_rejects_bad_format(bundle: Path) -> None:
    assert (
        runner.invoke(app, ["report", str(bundle), "--output", str(bundle / "report.md")]).exit_code
        == 3
    )
    assert runner.invoke(app, ["report", str(bundle), "--format", "html"]).exit_code == 2


def test_verify_requires_explicit_root(bundle: Path) -> None:
    assert runner.invoke(app, ["verify", str(bundle)]).exit_code == 2


def test_root_must_contain_configuration(project: Path) -> None:
    assert (
        runner.invoke(
            app, ["run", "-c", str(project / "release.yaml"), "--root", str(project / "dist")]
        ).exit_code
        == 2
    )


def test_cli_help_and_version() -> None:
    assert runner.invoke(app, ["--help"]).exit_code == 0
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert result.output.strip() == "ret 0.1.0"
