"""Glob syntax must not be mistaken for literal Windows reserved characters."""

import warnings
from pathlib import Path

import pytest
from pydantic import ValidationError

from ret.config import ArtifactExistsCheck, RequiredFileCheck
from ret.domain.paths import portable_path
from ret.evidence.artifacts import discover


@pytest.mark.parametrize("pattern", ["dist/**/*", "dist/*", "dist/**", "dist/?.[tx][xt]"])
def test_glob_syntax_is_valid_without_deprecated_path_apis(pattern: str) -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("error", DeprecationWarning)
        assert ArtifactExistsCheck(id="artifact", type="artifact-exists", pattern=pattern).pattern


@pytest.mark.parametrize("path", ["dist/*", "dist/?", "dist/[ab].txt"])
def test_literal_file_checks_still_reject_glob_syntax(path: str) -> None:
    with pytest.raises(ValidationError):
        RequiredFileCheck(id="file", type="required-file", path=path)


@pytest.mark.parametrize(
    "pattern",
    [
        "/dist/*",
        "C:/dist/*",
        "C:dist/*",
        "//host/share/*",
        "../dist/*",
        "a/../*",
        "a//b",
        "a\\*",
        "a:stream/*",
        "CON/*",
        "nul.txt/*",
        "COM1.*",
        "LPT\u00b9/*",
        "conin$/*",
        "CONOUT$.txt",
        "dir/NUL .txt",
        "trailing./*",
        "trailing /*",
        "a**b/*",
    ],
)
def test_unsafe_glob_components_are_rejected_on_every_platform(pattern: str) -> None:
    with pytest.raises(ValueError):
        portable_path(pattern, glob=True)


def test_glob_matching_preserves_case_order_duplicates_and_output_exclusion(tmp_path: Path) -> None:
    (tmp_path / "dist/sub").mkdir(parents=True)
    (tmp_path / "dist/output").mkdir()
    for relative in [
        "dist/b.txt",
        "dist/a.txt",
        "dist/sub/c.txt",
        "dist/C.TXT",
        "dist/output/x.txt",
    ]:
        (tmp_path / relative).write_bytes(b"synthetic")
    found = discover(tmp_path, ["dist/**/*", "dist/[ab].txt"], tmp_path / "dist/output")
    assert [file.relative_to(tmp_path).as_posix() for file in found] == [
        "dist/C.TXT",
        "dist/a.txt",
        "dist/b.txt",
        "dist/sub/c.txt",
    ]
    assert [file.name for file in discover(tmp_path, ["dist/?.txt"], tmp_path / "dist/output")] == [
        "a.txt",
        "b.txt",
    ]
