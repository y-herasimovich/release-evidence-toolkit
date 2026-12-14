"""Read commit and worktree state without reading personal Git configuration."""

import os
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from ret.domain.models import GitState
from ret.domain.paths import contained, reject_links, resolve_path
from ret.errors import OperationError
from ret.execution.process import run_process

MAX_GITFILE_BYTES = 64 * 1024


def _git_directory(marker: Path) -> Path | None:
    directory = marker
    if marker.is_file():
        # A Git worktree can store its metadata elsewhere and point to it via .git.
        with marker.open("rb") as stream:
            data = stream.read(MAX_GITFILE_BYTES + 1)
        if len(data) > MAX_GITFILE_BYTES or not data.startswith(b"gitdir: "):
            return None
        location = data.removeprefix(b"gitdir: ").rstrip(b"\r\n")
        if not location or any(char in location for char in (b"\x00", b"\r", b"\n")):
            return None
        directory = marker.parent / os.fsdecode(location)
        reject_links(directory)
        directory = resolve_path(directory)
    if not directory.is_dir():
        return None
    head = directory / "HEAD"
    reject_links(head)
    return directory if head.is_file() else None


def inspect_git(root: Path, output: str) -> GitState:
    if shutil.which("git") is None:
        return GitState(available=False, reason="git_unavailable")
    try:
        metadata = contained(root, ".git")
        if not metadata.exists():
            return GitState(available=False, reason="not_worktree_root")
        directory = _git_directory(metadata)
    except OperationError:
        return GitState(available=False, reason="unsafe_git_metadata")
    except (OSError, ValueError):
        return GitState(available=False, reason="git_io_failed")
    if directory is None:
        return GitState(available=False, reason="invalid_git_metadata")
    cancelled = False
    try:
        # Git for Windows rejects NUL as an exclusion file. Close the ordinary
        # file before Git opens it, and remove only this owned temporary tree.
        with TemporaryDirectory(prefix="ret-git-") as temporary:
            try:
                excludes = Path(temporary) / "excludes"
                excludes.write_bytes(b"")
                return _read_state(root, output, directory, excludes)
            except KeyboardInterrupt:
                cancelled = True
                raise
    except OSError:
        if cancelled:
            raise KeyboardInterrupt from None
        return GitState(available=False, reason="git_io_failed")


def _read_state(root: Path, output: str, directory: Path, excludes: Path) -> GitState:
    # Explicit --git-dir skips Git's discovery-time ownership check. Let Git
    # check ownership with discovery bounded to the selected root, then bind
    # both state reads to the confirmed metadata/worktree pair.
    ceiling = root.parent
    if os.pathsep in ceiling.as_posix():
        return GitState(available=False, reason="git_scope_failed")
    settings = ["-c", f"core.excludesFile={excludes}", "-c", "core.fsmonitor=false"]
    scope = run_process(
        ["git", *settings, "rev-parse", "--absolute-git-dir", "--show-toplevel"],
        root,
        10,
        capture=True,
        limit=256 * 1024,
        git_discovery_ceiling=ceiling,
    )
    if scope.status == "cancelled":
        raise KeyboardInterrupt
    paths = (scope.stdout or "").splitlines()
    if scope.status != "passed" or scope.truncated or list(map(Path, paths)) != [directory, root]:
        return GitState(available=False, reason="git_scope_failed")
    common = [
        "git",
        f"--git-dir={directory}",
        f"--work-tree={root}",
        *settings,
    ]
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
