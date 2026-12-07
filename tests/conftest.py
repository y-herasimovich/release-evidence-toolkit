"""Synthetic configurations; never rely on the user's repository or files."""

from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from ret.cli import app


@pytest.fixture
def project(tmp_path: Path) -> Path:
    (tmp_path / "VERSION").write_text("0.1.0\n", encoding="utf-8")
    (tmp_path / "LICENSE").write_text("Synthetic test license\n", encoding="utf-8")
    (tmp_path / "dist").mkdir()
    (tmp_path / "dist" / "sample.txt").write_text("Synthetic release artifact\n", encoding="utf-8")
    (tmp_path / "release.yaml").write_text(
        yaml.safe_dump(
            {
                "schema_version": 1,
                "project": {"name": "synthetic-project", "version": "0.1.0"},
                "checks": [{"id": "license", "type": "required-file", "path": "LICENSE"}],
                "artifacts": ["dist/**/*"],
            }
        ),
        encoding="utf-8",
    )
    return tmp_path


@pytest.fixture
def bundle(project: Path) -> Path:
    result = CliRunner().invoke(app, ["run", "--config", str(project / "release.yaml")])
    assert result.exit_code == 0, result.output
    return next((project / ".ret/evidence").glob("run-*"))
