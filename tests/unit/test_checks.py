from pathlib import Path

import pytest
from pydantic import TypeAdapter

from ret.checks import run_check
from ret.config import Check


@pytest.mark.parametrize(
    ("kind", "path", "expected"),
    [
        ("required-file", "LICENSE", "passed"),
        ("required-file", "missing", "failed"),
        ("required-file", "dist", "failed"),
        ("forbidden-file", "missing", "passed"),
        ("forbidden-file", "LICENSE", "failed"),
        ("forbidden-file", "dist", "failed"),
        ("version-match", "VERSION", "passed"),
        ("version-match", "LICENSE", "failed"),
        ("version-match", "missing", "error"),
    ],
)
def test_file_check_outcomes(project: Path, kind: str, path: str, expected: str) -> None:
    check = TypeAdapter(Check).validate_python({"id": "file", "type": kind, "path": path})
    result = run_check(check, project, "0.1.0", ".ret/evidence")
    assert result.status == expected
    assert result.started_at.utcoffset().total_seconds() == 0
    assert result.finished_at >= result.started_at
    assert result.duration_seconds >= 0


@pytest.mark.parametrize(("pattern", "expected"), [("dist/**/*", "passed"), ("none/*", "failed")])
def test_artifact_existence_check(project: Path, pattern: str, expected: str) -> None:
    check = TypeAdapter(Check).validate_python(
        {"id": "artifact", "type": "artifact-exists", "pattern": pattern}
    )
    assert run_check(check, project, "0.1.0", ".ret/evidence").status == expected


def test_version_read_is_bounded(project: Path) -> None:
    (project / "VERSION").write_bytes(b"x" * 65537)
    check = TypeAdapter(Check).validate_python(
        {"id": "version", "type": "version-match", "path": "VERSION"}
    )
    assert run_check(check, project, "0.1.0", ".ret/evidence").status == "error"
