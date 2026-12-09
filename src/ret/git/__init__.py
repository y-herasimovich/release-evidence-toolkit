"""Read commit and worktree state without reading personal Git configuration."""

import os
import shutil
from pathlib import Path

from ret.domain.models import GitState
from ret.domain.paths import contained
from ret.errors import OperationError
from ret.execution.process import run_process


def inspect_git(root: Path, output: str) -> GitState:
    if shutil.which("git") is None:
        return GitState(available=False, reason="git_unavailable")
    # Avoid discovering an unrelated ancestor repository.
    try:
        metadata = contained(root, ".git")
    except OperationError:
        return GitState(available=False, reason="unsafe_git_metadata")
    if not metadata.exists():
        return GitState(available=False, reason="not_worktree_root")
    common = ["git", "-c", f"core.excludesFile={os.devnull}", "-c", "core.fsmonitor=false"]
    head = run_process(
        [*common, "rev-parse", "--verify", "HEAD"], root, 10, capture=True, limit=256
    )
    if head.status == "cancelled":
        raise KeyboardInterrupt
    status = run_process(
        [
            *common,
            "status",
            "--porcelain=v1",
            "--untracked-files=all",
            "--ignore-submodules=none",
            "--",
            ".",
            f":(exclude){output}/**",
            f":(exclude){output}",
        ],
        root,
        10,
        capture=True,
        limit=65536,
    )
    if status.status == "cancelled":
        raise KeyboardInterrupt
    if status.status != "passed":
        return GitState(available=False, reason="git_status_failed")
    commit = (head.stdout or "").strip() if head.status == "passed" else None
    return GitState(available=True, commit=commit, dirty=bool(status.stdout) or status.truncated)
