from pathlib import Path

import pytest

from ret import git
from ret.execution.process import ProcessResult


@pytest.mark.parametrize("cancel_call", [1, 2])
def test_git_inspection_does_not_swallow_cancellation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, cancel_call: int
) -> None:
    (tmp_path / ".git").mkdir()
    calls = 0

    def cancelled(*args, **kwargs):
        nonlocal calls
        calls += 1
        return (
            ProcessResult("cancelled", -2)
            if calls == cancel_call
            else ProcessResult("passed", 0, stdout="0" * 40)
        )

    monkeypatch.setattr(git, "run_process", cancelled)
    with pytest.raises(KeyboardInterrupt):
        git.inspect_git(tmp_path, ".ret/evidence")
    assert calls == cancel_call
