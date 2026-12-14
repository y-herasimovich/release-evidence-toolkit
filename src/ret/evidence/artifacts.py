"""Link-safe discovery and streamed SHA-256 with concurrent-change detection."""

import fnmatch
import hashlib
import os
import sys
from collections.abc import Iterator, Sequence
from os import stat_result
from pathlib import Path

from ret.domain.models import Artifact
from ret.domain.paths import contained, portable_path, reject_links
from ret.errors import ArtifactNotFoundError, OperationError


def discover(root: Path, patterns: Sequence[str], output: Path) -> list[Path]:
    matches: set[Path] = set()

    def visit(directory: Path, segments: list[str]) -> Iterator[Path]:
        if directory == output or directory.is_relative_to(output):
            return
        reject_links(directory)
        if not segments:
            if directory.is_file():
                yield directory
            return
        if not directory.is_dir():
            return
        segment, rest = segments[0], segments[1:]
        if segment == "**":
            yield from visit(directory, rest)
        for child in sorted(directory.iterdir()):
            if child == output or child.is_relative_to(output):
                continue
            if segment == "**" or fnmatch.fnmatchcase(child.name, segment):
                reject_links(child)
                if segment == "**":
                    if child.is_dir():
                        yield from visit(child, segments)
                    elif not rest and child.is_file():
                        yield child
                else:
                    yield from visit(child, rest)

    try:
        for pattern in patterns:
            portable_path(pattern, glob=True)
            found = list(visit(root, pattern.split("/")))
            if not found:
                raise ArtifactNotFoundError(
                    f"Artifact pattern '{pattern}' matched no regular files."
                )
            matches.update(found)
        return sorted(matches, key=lambda path: path.relative_to(root).as_posix())
    except (OSError, ValueError, RecursionError) as exc:
        raise OperationError(
            "Cannot discover artifacts; check paths, links and file access."
        ) from exc


def hash_artifact(root: Path, relative: str) -> Artifact:
    path = contained(root, relative)
    try:
        before = path.stat()
        if not path.is_file():
            raise OperationError(f"Artifact '{relative}' is not a regular file.")
        digest = hashlib.sha256()
        size = 0
        with path.open("rb") as stream:
            opened = os.fstat(stream.fileno())
            while chunk := stream.read(1024 * 1024):
                size += len(chunk)
                digest.update(chunk)
            after_open = os.fstat(stream.fileno())
        after = path.stat()

        def signature(stat: stat_result) -> tuple[int, ...]:
            fields = (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns)
            # Windows path stat reports creation time as deprecated ctime, while
            # fstat can report ChangeTime. Compare ctime within each accessor.
            return fields if sys.platform == "win32" else (*fields, stat.st_ctime_ns)

        if (
            not (
                signature(before) == signature(opened) == signature(after_open) == signature(after)
            )
            or before.st_ctime_ns != after.st_ctime_ns
            or opened.st_ctime_ns != after_open.st_ctime_ns
            or size != before.st_size
        ):
            raise OperationError(
                f"Artifact '{relative}' changed while hashing; retry after writers stop."
            )
        return Artifact(path=relative, size=size, sha256=digest.hexdigest())
    except OSError as exc:
        raise OperationError(
            f"Cannot read artifact '{relative}'; check existence and access."
        ) from exc
