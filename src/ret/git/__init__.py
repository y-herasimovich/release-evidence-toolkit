"""Read commit and worktree state without reading personal Git configuration."""

import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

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
    cancelled = False
    try:
        # Git for Windows rejects NUL as an exclusion file. Close the ordinary
        # file before Git opens it, and remove only this owned temporary tree.
        with TemporaryDirectory(prefix="ret-git-") as temporary:
            try:
                excludes = Path(temporary) / "excludes"
                excludes.write_bytes(b"")
                return _read_state(root, output, excludes)
            except KeyboardInterrupt:
                cancelled = True
                raise
    except OSError:
        if cancelled:
            raise KeyboardInterrupt from None
        return GitState(available=False, reason="git_io_failed")


def _read_state(root: Path, output: str, excludes: Path) -> GitState:
    common = ["git", "-c", f"core.excludesFile={excludes}", "-c", "core.fsmonitor=false"]
    head = run_process(
        [*common, "rev-parse", "--verify", "HEAD"], root, 10, capture=True, limit=256
    )
    if head.status == "cancelled":
        raise KeyboardInterrupt
    owned_temporary = excludes.parent.resolve()
    selected_root = root.resolve()
    extra_exclusions = (
        [f":(literal,exclude){owned_temporary.relative_to(selected_root).as_posix()}"]
        if owned_temporary.is_relative_to(selected_root)
        else []
    )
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
            *extra_exclusions,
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
