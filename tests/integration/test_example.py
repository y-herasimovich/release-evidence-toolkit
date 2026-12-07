"""Exercise the shipped sample in isolation instead of reusing its generated output."""

import shutil
from pathlib import Path

from typer.testing import CliRunner

from ret.cli import app
from ret.evidence.bundle import load_evidence
from ret.verification import verify_bundle


def test_shipped_example_runs_all_declared_checks(tmp_path: Path) -> None:
    source = Path(__file__).parents[2] / "examples/sample-project"
    project = tmp_path / "sample project"
    shutil.copytree(source, project, ignore=shutil.ignore_patterns(".ret", "dist", "__pycache__"))
    result = CliRunner().invoke(app, ["run", "--config", str(project / "release.yaml")])
    assert result.exit_code == 0, result.output
    bundle = next((project / ".ret/evidence").glob("run-*"))
    evidence = load_evidence(bundle)
    assert len(evidence.checks) == 6
    assert all(check.status == "passed" for check in evidence.checks)
    assert [artifact.path for artifact in verify_bundle(bundle, project).artifacts] == [
        "dist/sample.txt"
    ]
