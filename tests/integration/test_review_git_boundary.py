import json
import subprocess
from pathlib import Path

import pytest
from typer.testing import CliRunner

from ret.cli import app
from ret.git import inspect_git


def git(root: Path, *args: str) -> str:
    return subprocess.run(
        [
            "git",
            "-c",
            "core.hooksPath=",
            "-c",
            "commit.gpgSign=false",
            "-c",
            "user.name=Synthetic Maintainer",
            "-c",
            "user.email=maintainer@example.invalid",
            *args,
        ],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=15,
    ).stdout.strip()


def init_repository(root: Path, *, commit: bool = True) -> str | None:
    git(root, "init", "-b", "main")
    (root / ".git/info/exclude").write_text(
        "/nested/\n/release.yaml\n/review-output/\n", encoding="utf-8"
    )
    if not commit:
        return None
    (root / "tracked.txt").write_text(root.name, encoding="utf-8")
    git(root, "add", "tracked.txt")
    git(root, "commit", "-m", "test: create synthetic fixture")
    return git(root, "rev-parse", "HEAD")


def run(root: Path, check: str, expected_exit: int) -> dict:
    config = root / "release.yaml"
    output = f"review-output/case-{expected_exit}"
    config.write_text(
        'schema_version: 1\nproject: {name: synthetic, version: "1"}\n'
        f"checks: [{check}]\noutput: {{directory: {output}}}\n",
        encoding="utf-8",
    )
    result = CliRunner().invoke(app, ["run", "--config", str(config)])
    assert result.exit_code == expected_exit, result.output
    return json.loads(next((root / output).glob("run-*/evidence.json")).read_text(encoding="utf-8"))


@pytest.mark.parametrize("marker", ["absent", "empty", "malformed-directory", "malformed-pointer"])
def test_invalid_nested_marker_never_certifies_parent(tmp_path: Path, marker: str) -> None:
    parent_commit = init_repository(tmp_path)
    child = tmp_path / "nested"
    child.mkdir()
    (child / "untracked.txt").write_text("synthetic change", encoding="utf-8")
    metadata = child / ".git"
    if marker in {"empty", "malformed-directory"}:
        metadata.mkdir()
        if marker == "malformed-directory":
            (metadata / "HEAD").write_text("malformed\n", encoding="utf-8")
    elif marker == "malformed-pointer":
        metadata.write_text("invalid pointer\n", encoding="utf-8")
    assert not git(tmp_path, "status", "--porcelain")

    snapshot = run(child, "{id: file, type: required-file, path: untracked.txt}", 0)
    assert snapshot["git"]["available"] is False
    assert snapshot["git"]["commit"] is None
    assert parent_commit != snapshot["git"]["commit"]
    explicit = run(child, "{id: git, type: git-clean}", 3)
    assert explicit["checks"][0]["status"] == "error"
    assert explicit["git"]["available"] is False
    assert explicit["git"]["commit"] is None


@pytest.mark.parametrize("kind", ["ordinary", "nested", "linked", "unborn"])
def test_valid_git_worktrees_report_their_own_state(tmp_path: Path, kind: str) -> None:
    repository = tmp_path / "primary"
    repository.mkdir()
    parent_commit = init_repository(repository, commit=kind != "unborn")
    root = repository
    expected_commit = parent_commit
    if kind == "nested":
        root = repository / "nested"
        root.mkdir()
        expected_commit = init_repository(root)
        assert expected_commit != parent_commit
    elif kind == "linked":
        root = tmp_path / "linked worktree"
        git(repository, "worktree", "add", "--detach", str(root), "HEAD")
        assert (root / ".git").is_file()

    clean = run(root, "{id: git, type: git-clean}", 0)
    assert clean["checks"][0]["status"] == "passed"
    assert clean["git"] == {
        "available": True,
        "commit": expected_commit,
        "dirty": False,
        "reason": None,
    }
    (root / "untracked.txt").write_text("synthetic change", encoding="utf-8")
    if kind == "nested":
        assert not git(repository, "status", "--porcelain")
    dirty = run(root, "{id: git, type: git-clean}", 1)
    assert dirty["checks"][0]["status"] == "failed"
    assert dirty["git"] == {**clean["git"], "dirty": True}


def test_git_binding_preserves_native_ownership_refusal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repository = tmp_path / "synthetic"
    repository.mkdir()
    init_repository(repository)
    config = tmp_path / "empty.gitconfig"
    config.touch()
    popen = subprocess.Popen
    calls = []

    def reject_owner(argv, *args, **kwargs):
        calls.append(argv)
        # Exercise Git's own ownership check without changing OS ownership.
        kwargs["env"] = {
            **kwargs["env"],
            "GIT_TEST_ASSUME_DIFFERENT_OWNER": "1",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": str(config),
        }
        return popen(argv, *args, **kwargs)

    monkeypatch.setattr(subprocess, "Popen", reject_owner)
    state = inspect_git(repository, ".ret/evidence")
    assert state.available is False and state.commit is None
    assert len(calls) == 1
    assert str(repository) not in state.model_dump_json()
