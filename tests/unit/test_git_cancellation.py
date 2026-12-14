import subprocess
from pathlib import Path

import pytest

from ret import git
from ret.execution.process import ProcessResult


@pytest.mark.parametrize("cancel_call", [1, 2, 3])
def test_git_inspection_does_not_swallow_cancellation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, cancel_call: int
) -> None:
    subprocess.run(["git", "init", "-b", "main"], cwd=tmp_path, check=True, capture_output=True)
    calls = 0

    def cancelled(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == cancel_call:
            return ProcessResult("cancelled", -2)
        if calls == 1:
            return ProcessResult("passed", 0, stdout=f"{tmp_path / '.git'}\n{tmp_path}\n")
        return ProcessResult("passed", 0, stdout="0" * 40)

    monkeypatch.setattr(git, "run_process", cancelled)
    with pytest.raises(KeyboardInterrupt):
        git.inspect_git(tmp_path, ".ret/evidence")
    assert calls == cancel_call
