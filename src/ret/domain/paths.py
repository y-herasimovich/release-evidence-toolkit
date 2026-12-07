"""Conservative portable paths. Links and Windows junctions are unsupported."""

from pathlib import Path, PurePosixPath, PureWindowsPath

from ret.errors import OperationError


def portable_path(value: str, *, glob: bool = False) -> str:
    parts = value.split("/")
    if (
        not value
        or "\\" in value
        or PureWindowsPath(value).drive
        or PurePosixPath(value).is_absolute()
        or any(part in {"", ".", ".."} for part in parts)
        or any(part.endswith((".", " ")) or PureWindowsPath(part).is_reserved() for part in parts)
        or any(ord(char) < 32 or ord(char) == 127 for char in value)
        or any(char in value for char in ':<>|"')
        or (not glob and any(char in value for char in "*?[]"))
    ):
        raise ValueError(
            "Use a nonempty relative POSIX path without traversal or reserved characters."
        )
    if glob and any("**" in part and part != "**" for part in parts):
        raise ValueError("The recursive wildcard ** must occupy a complete path segment.")
    return value


def reject_links(path: Path) -> None:
    for candidate in (*reversed(path.absolute().parents), path.absolute()):
        if candidate.is_symlink() or candidate.is_junction():
            raise OperationError("Symbolic links and junctions are not supported.")


def project_root(path: Path) -> Path:
    reject_links(path)
    root = path.resolve()
    if not root.is_dir():
        raise OperationError("The project root must be an accessible directory.")
    return root


def contained(root: Path, relative: str) -> Path:
    try:
        portable_path(relative)
    except ValueError as exc:
        raise OperationError(str(exc)) from exc
    result = root.joinpath(*relative.split("/"))
    reject_links(result)
    if not result.resolve().is_relative_to(root):
        raise OperationError("Path escapes the project root.")
    return result
