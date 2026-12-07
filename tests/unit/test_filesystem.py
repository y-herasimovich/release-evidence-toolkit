import hashlib
from pathlib import Path

import pytest

from ret.domain.paths import contained, portable_path
from ret.errors import OperationError
from ret.evidence.artifacts import discover, hash_artifact


@pytest.mark.parametrize(
    "path",
    [
        "../outside",
        "/absolute",
        "C:/secret",
        "C:secret",
        "\\\\server\\file",
        "a/../b",
        "a//b",
        "a\\b",
        "a\nb",
        ".",
        "",
        "a:stream",
    ],
)
def test_nonportable_or_escaping_paths_are_rejected(path: str) -> None:
    with pytest.raises(ValueError):
        portable_path(path)


def test_artifacts_are_deduplicated_sorted_and_output_is_excluded(project: Path) -> None:
    output = project / "dist/evidence"
    output.mkdir()
    (output / "old.json").write_text("excluded", encoding="utf-8")
    (project / "dist/é space.txt").write_text("unicode", encoding="utf-8")
    paths = discover(project, ["dist/**/*", "dist/*.txt"], output)
    assert [path.relative_to(project).as_posix() for path in paths] == [
        "dist/sample.txt",
        "dist/é space.txt",
    ]


def test_recursive_glob_matches_nested_and_root_files(project: Path) -> None:
    (project / "dist/sub").mkdir()
    (project / "dist/sub/nested.bin").write_bytes(b"abc")
    assert len(discover(project, ["dist/**"], project / ".ret/evidence")) == 2
    assert len(discover(project, ["dist/**/*.bin"], project / ".ret/evidence")) == 1


def test_missing_pattern_is_not_silently_ignored(project: Path) -> None:
    with pytest.raises(OperationError, match="matched no"):
        discover(project, ["dist/*", "missing/*"], project / ".ret/evidence")


def test_streamed_hash_matches_known_sha256(tmp_path: Path) -> None:
    data = b"synthetic\x00" * 400000
    (tmp_path / "large.bin").write_bytes(data)
    artifact = hash_artifact(tmp_path, "large.bin")
    assert artifact.size == len(data)
    assert artifact.sha256 == hashlib.sha256(data).hexdigest()


def test_missing_artifact_is_actionable(tmp_path: Path) -> None:
    with pytest.raises(OperationError, match="Cannot read artifact"):
        hash_artifact(tmp_path, "missing.bin")


def test_symlinks_are_rejected_before_hashing_or_discovery(project: Path) -> None:
    link = project / "dist/link.txt"
    try:
        link.symlink_to(project / "VERSION")
    except OSError:
        pytest.skip("This host cannot create symlinks.")
    with pytest.raises(OperationError, match="links"):
        hash_artifact(project, "dist/link.txt")
    with pytest.raises(OperationError, match="links"):
        discover(project, ["dist/**/*"], project / ".ret/evidence")


def test_symlink_parent_is_rejected_even_for_missing_child(project: Path) -> None:
    try:
        (project / "linked").symlink_to(project / "dist", target_is_directory=True)
    except OSError:
        pytest.skip("This host cannot create symlinks.")
    with pytest.raises(OperationError):
        contained(project, "linked/missing")


def test_concurrent_artifact_modification_is_detected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ret.evidence import artifacts

    path = tmp_path / "changing.bin"
    path.write_bytes(b"before")
    original = artifacts.os.fstat
    count = 0

    def modify_during_read(descriptor: int):
        nonlocal count
        count += 1
        if count == 2:
            path.write_bytes(b"after - concurrent write")
        return original(descriptor)

    monkeypatch.setattr(artifacts.os, "fstat", modify_during_read)
    with pytest.raises(OperationError, match="changed while hashing"):
        hash_artifact(tmp_path, path.name)


@pytest.mark.parametrize("name", ["CON", "nul.txt", "sub/LPT1", "trailing.", "trailing "])
def test_windows_reserved_names_are_rejected_on_every_platform(name: str) -> None:
    with pytest.raises(ValueError):
        portable_path(name)


def test_inaccessible_artifact_is_an_actionable_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "private.bin"
    path.write_bytes(b"synthetic")
    original = Path.open

    def denied(self, *args, **kwargs):
        if self == path:
            raise PermissionError("synthetic inaccessible file")
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "open", denied)
    with pytest.raises(OperationError, match="access") as caught:
        hash_artifact(tmp_path, path.name)
    assert str(tmp_path) not in str(caught.value)
