"""Real Git exclusion files and cleanup; synthetic-only diagnostic fault injection."""

import subprocess
import tempfile
from pathlib import Path

import pytest

from ret import git
from ret.execution.process import ProcessResult


def test_git_exclusion_is_a_closed_regular_file_and_is_cleaned(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repository = tmp_path / "repository"
    repository.mkdir()
    subprocess.run(["git", "init", "-b", "main"], cwd=repository, check=True, capture_output=True)
    (repository / ".gitignore").write_text("*\n", encoding="utf-8")
    temp = tmp_path / "tool temp"
    temp.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(temp))
    actual_run = git.run_process
    exclusions = []

    def observe(argv, *args, **kwargs):
        if not exclusions:
            assert kwargs["git_discovery_ceiling"] == repository.parent
            assert argv[-2:] == ["--absolute-git-dir", "--show-toplevel"]
        else:
            assert argv[1:3] == [
                f"--git-dir={repository / '.git'}",
                f"--work-tree={repository}",
            ]
        setting = next(arg for arg in argv if arg.startswith("core.excludesFile="))
        exclusion = Path(setting.split("=", 1)[1])
        assert exclusion.is_file(), "Git must receive an ordinary file, not a null device"
        assert exclusion.read_bytes() == b""
        exclusions.append(exclusion)
        return actual_run(argv, *args, **kwargs)

    monkeypatch.setattr(git, "run_process", observe)
    state = git.inspect_git(repository, ".ret/evidence")
    assert state.available and state.dirty is False
    assert exclusions and all(not path.exists() for path in exclusions)
    assert not list(temp.iterdir())


def test_temporary_directory_inside_worktree_does_not_make_clean_git_dirty(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    subprocess.run(["git", "init", "-b", "main"], cwd=tmp_path, check=True, capture_output=True)
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    clean = git.inspect_git(tmp_path, ".ret/evidence")
    assert clean.available and clean.dirty is False
    (tmp_path / "unrelated.txt").write_bytes(b"synthetic untracked change")
    dirty = git.inspect_git(tmp_path, ".ret/evidence")
    assert dirty.available and dirty.dirty is True
    assert sorted(path.name for path in tmp_path.iterdir()) == [".git", "unrelated.txt"]


def test_cancellation_precedes_a_secondary_temp_cleanup_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    subprocess.run(["git", "init", "-b", "main"], cwd=tmp_path, check=True, capture_output=True)
    actual = git.TemporaryDirectory
    owned = []

    class CleanupFailure:
        def __init__(self, **kwargs):
            self.context = actual(dir=tmp_path, **kwargs)

        def __enter__(self):
            name = self.context.__enter__()
            owned.append(Path(name))
            return name

        def __exit__(self, *args):
            self.context.__exit__(*args)
            raise PermissionError("synthetic cleanup denial")

    def cancelled(*args):
        raise KeyboardInterrupt

    monkeypatch.setattr(git, "TemporaryDirectory", CleanupFailure)
    monkeypatch.setattr(git, "_read_state", cancelled)
    with pytest.raises(KeyboardInterrupt):
        git.inspect_git(tmp_path, ".ret/evidence")
    assert owned and all(not path.exists() for path in owned)


@pytest.mark.parametrize("cancelled", [False, True])
def test_git_errors_and_cancellation_clean_tempfiles_without_disclosing_raw_diagnostics(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, cancelled: bool
) -> None:
    subprocess.run(["git", "init", "-b", "main"], cwd=tmp_path, check=True, capture_output=True)
    temp = tmp_path / "temporary"
    temp.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(temp))
    payload = "C:/Users/SyntheticPrivate HOST-SYNTHETIC S-1-5-21-111-222 token=synthetic-only"

    def rejected(*args, **kwargs):
        return ProcessResult("cancelled" if cancelled else "failed", 128, stderr=payload)

    monkeypatch.setattr(git, "run_process", rejected)
    if cancelled:
        with pytest.raises(KeyboardInterrupt):
            git.inspect_git(tmp_path, ".ret/evidence")
    else:
        result = git.inspect_git(tmp_path, ".ret/evidence")
        assert not result.available and result.reason == "git_scope_failed"
        assert all(
            marker not in result.model_dump_json()
            for marker in ["SyntheticPrivate", "HOST-SYNTHETIC", "S-1-5", "token="]
        )
    assert not list(temp.iterdir())
