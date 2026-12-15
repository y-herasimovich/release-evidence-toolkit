"""Deterministic stat/read fault injection, plus real unchanged synthetic files."""

import hashlib
import os
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import BinaryIO

import pytest

from ret.errors import OperationError
from ret.evidence.artifacts import hash_artifact


@pytest.mark.parametrize(
    "name", ["empty.bin", "large.bin", "space name.bin", "za\u017c\u00f3\u0142\u0107.bin"]
)
def test_unchanged_files_hash_with_streamed_sha256(tmp_path: Path, name: str) -> None:
    data = b"" if name == "empty.bin" else b"synthetic\x00" * 400000
    (tmp_path / name).write_bytes(data)
    result = hash_artifact(tmp_path, name)
    assert result.sha256 == hashlib.sha256(data).hexdigest()
    assert result.size == len(data)


def test_windows_path_and_handle_ctime_are_not_assumed_equivalent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "stable.bin"
    path.write_bytes(b"synthetic")
    original = os.fstat

    def handle_stat(descriptor):
        actual = original(descriptor)
        fields = {
            name: getattr(actual, name)
            for name in ["st_dev", "st_ino", "st_size", "st_mtime_ns", "st_ctime_ns"]
        }
        fields["st_ctime_ns"] = path.stat().st_ctime_ns + 1000000000
        return SimpleNamespace(**fields)

    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr(os, "fstat", handle_stat)
    assert hash_artifact(tmp_path, path.name).sha256 == hashlib.sha256(b"synthetic").hexdigest()


@pytest.mark.parametrize("field", ["st_ino", "st_dev", "st_mtime_ns", "st_ctime_ns"])
def test_observable_handle_changes_still_fail_hashing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, field: str
) -> None:
    path = tmp_path / "changing.bin"
    path.write_bytes(b"synthetic")
    original = os.fstat
    calls = 0

    def changed(descriptor):
        nonlocal calls
        calls += 1
        actual = original(descriptor)
        fields = {
            name: getattr(actual, name)
            for name in ["st_dev", "st_ino", "st_size", "st_mtime_ns", "st_ctime_ns"]
        }
        if calls == 2:
            fields[field] += 1
        return SimpleNamespace(**fields)

    monkeypatch.setattr(os, "fstat", changed)
    with pytest.raises(OperationError, match="changed while hashing"):
        hash_artifact(tmp_path, path.name)


def test_same_size_content_write_during_hashing_is_detected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "same-size.bin"
    path.write_bytes(b"before")
    before = path.stat()
    original = os.fstat
    calls = 0

    def mutate(descriptor):
        nonlocal calls
        calls += 1
        if calls == 2:
            path.write_bytes(b"after!")
            os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns + 10000000))
        return original(descriptor)

    monkeypatch.setattr(os, "fstat", mutate)
    with pytest.raises(OperationError, match="changed while hashing"):
        hash_artifact(tmp_path, path.name)


def test_path_replacement_during_open_is_rejected_or_blocked_by_windows_sharing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "original.bin"
    replacement = tmp_path / "replacement.bin"
    path.write_bytes(b"before")
    replacement.write_bytes(b"after!")
    original = os.fstat
    blocked = False
    calls = 0

    def replace(descriptor):
        nonlocal calls, blocked
        calls += 1
        if calls == 2:
            try:
                replacement.replace(path)
            except PermissionError:
                if os.name != "nt":
                    raise
                blocked = True
        return original(descriptor)

    monkeypatch.setattr(os, "fstat", replace)
    try:
        result = hash_artifact(tmp_path, path.name)
    except OperationError as error:
        assert "changed while hashing" in str(error)
        assert not blocked
    else:
        assert blocked, "A supported replacement must not be accepted as the opened file"
        assert result.sha256 == hashlib.sha256(b"before").hexdigest()


def test_file_identity_swap_after_close_is_detected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "identity.bin"
    path.write_bytes(b"synthetic")
    real_open = Path.open
    real_stat = Path.stat
    opened_stream: BinaryIO | None = None
    injected = False

    def observe_open(self, *args, **kwargs):
        nonlocal opened_stream
        stream = real_open(self, *args, **kwargs)
        if self == path:
            opened_stream = stream
        return stream

    def stat_with_swapped_identity(self, *args, **kwargs):
        nonlocal injected
        actual = real_stat(self, *args, **kwargs)
        if self != path or opened_stream is None or not opened_stream.closed:
            return actual
        injected = True
        return SimpleNamespace(
            st_mode=actual.st_mode,
            st_dev=actual.st_dev,
            st_ino=actual.st_ino + 1,
            st_size=actual.st_size,
            st_mtime_ns=actual.st_mtime_ns,
            st_ctime_ns=actual.st_ctime_ns,
        )

    monkeypatch.setattr(Path, "open", observe_open)
    monkeypatch.setattr(Path, "stat", stat_with_swapped_identity)
    with pytest.raises(OperationError, match="changed while hashing"):
        hash_artifact(tmp_path, path.name)
    assert injected, "Expected to inject a different identity after the file stream closed"


def test_stream_read_error_is_sanitized(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "read-error.bin"
    path.write_bytes(b"synthetic")
    original = Path.open

    class BrokenRead:
        def __enter__(self):
            self.stream = original(path, "rb")
            return self

        def __exit__(self, *args):
            self.stream.close()

        def fileno(self):
            return self.stream.fileno()

        def read(self, size):
            raise OSError("synthetic-sensitive-machine-marker")

    def open_file(self, *args, **kwargs):
        return BrokenRead() if self == path else original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "open", open_file)
    with pytest.raises(OperationError, match="Cannot read artifact") as caught:
        hash_artifact(tmp_path, path.name)
    assert "synthetic-sensitive" not in str(caught.value)
