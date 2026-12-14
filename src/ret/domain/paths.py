"""Conservative portable paths. Links and Windows junctions are unsupported."""

from pathlib import Path, PurePosixPath, PureWindowsPath

from ret.errors import OperationError

_WINDOWS_DEVICES = {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"} | {
    prefix + digit for prefix in ("COM", "LPT") for digit in "123456789\u00b9\u00b2\u00b3"
}


def _reserved_component(value: str) -> bool:
    # Check device stems separately from glob operators. is_reserved() treats *
    # and ? as invalid literal names on Windows and is deprecated in Python 3.13.
    stem = value.partition(".")[0].rstrip(" ").upper()
    return value.endswith((".", " ")) or stem in _WINDOWS_DEVICES


def portable_path(value: str, *, glob: bool = False) -> str:
    try:
        value.encode("utf-8")
    except UnicodeError as exc:
        raise ValueError("Paths must contain valid Unicode text.") from exc
    parts = value.split("/")
    if (
        not value
        or "\\" in value
        or PureWindowsPath(value).drive
        or PurePosixPath(value).is_absolute()
        or any(part in {"", ".", ".."} for part in parts)
        or any(_reserved_component(part) for part in parts)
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
    try:
        absolute = path.absolute()
        for candidate in (*reversed(absolute.parents), absolute):
            if candidate.is_symlink() or candidate.is_junction():
                raise OperationError("Symbolic links and junctions are not supported.")
    except (OSError, ValueError) as exc:
        raise OperationError(
            "Cannot inspect path; check length, permissions and filesystem access."
        ) from exc


def resolve_path(path: Path) -> Path:
    try:
        return path.resolve()
    except (OSError, ValueError, RuntimeError) as exc:
        # Python 3.12 reports a symlink-resolution loop as RuntimeError.
        raise OperationError("Cannot resolve path; check length, permissions and links.") from exc


def project_root(path: Path) -> Path:
    reject_links(path)
    root = resolve_path(path)
    try:
        if not root.is_dir():
            raise OperationError("The project root must be an accessible directory.")
    except (OSError, ValueError) as exc:
        raise OperationError(
            "Cannot access the project root; check permissions and path length."
        ) from exc
    return root


def contained(root: Path, relative: str) -> Path:
    try:
        portable_path(relative)
    except ValueError as exc:
        raise OperationError(str(exc)) from exc
    result = root.joinpath(*relative.split("/"))
    reject_links(result)
    if not resolve_path(result).is_relative_to(root):
        raise OperationError("Path escapes the project root.")
    return result
