import subprocess
from pathlib import Path

from ret.checks import run_check
from ret.config import GitCleanCheck
from ret.git import inspect_git


def git(root: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "core.hooksPath=", *args], cwd=root, check=True, capture_output=True
    )


def test_git_clean_check_uses_only_a_synthetic_repository(tmp_path: Path) -> None:
    git(tmp_path, "init", "-b", "main")
    git(tmp_path, "config", "--local", "user.name", "Synthetic Maintainer")
    git(tmp_path, "config", "--local", "user.email", "maintainer@example.invalid")
    (tmp_path / "VERSION").write_text("0.1.0\n", encoding="utf-8")
    git(tmp_path, "add", "VERSION")
    git(tmp_path, "commit", "-m", "test: create synthetic fixture")
    check = GitCleanCheck(id="clean", type="git-clean")
    assert run_check(check, tmp_path, "0.1.0", ".ret/evidence").status == "passed"
    state = inspect_git(tmp_path, ".ret/evidence")
    assert state.available and not state.dirty and len(state.commit) == 40
    (tmp_path / ".ret/evidence/run-test").mkdir(parents=True)
    (tmp_path / ".ret/evidence/run-test/evidence.json").write_text("synthetic", encoding="utf-8")
    assert run_check(check, tmp_path, "0.1.0", ".ret/evidence").status == "passed"
    (tmp_path / "untracked").write_text("synthetic", encoding="utf-8")
    assert run_check(check, tmp_path, "0.1.0", ".ret/evidence").status == "failed"


def test_git_does_not_discover_an_ancestor_repository(tmp_path: Path) -> None:
    git(tmp_path, "init", "-b", "main")
    child = tmp_path / "child"
    child.mkdir()
    assert not inspect_git(child, ".ret/evidence").available


def test_git_check_reports_unavailable_repository_as_error(tmp_path: Path) -> None:
    assert (
        run_check(
            GitCleanCheck(id="git", type="git-clean"), tmp_path, "0.1.0", ".ret/evidence"
        ).status
        == "error"
    )
