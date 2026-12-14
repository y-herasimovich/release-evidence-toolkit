"""Exercise real Windows reparse points and sharing denial, without changing ACLs."""

import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from ret.cli import app
from ret.domain.paths import contained, project_root
from ret.errors import OperationError
from ret.evidence.artifacts import discover, hash_artifact

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows junction and sharing APIs")


def test_real_junction_is_rejected_as_root_parent_and_artifact(tmp_path: Path) -> None:
    import _winapi

    target = tmp_path / "target"
    target.mkdir()
    (target / "file.txt").write_bytes(b"synthetic")
    junction = tmp_path / "junction"
    _winapi.CreateJunction(str(target), str(junction))
    assert junction.is_junction()
    try:
        with pytest.raises(OperationError, match="links"):
            project_root(junction)
        with pytest.raises(OperationError, match="links"):
            contained(tmp_path, "junction/missing")
        with pytest.raises(OperationError, match="links"):
            hash_artifact(tmp_path, "junction/file.txt")
        with pytest.raises(OperationError, match="links"):
            discover(tmp_path, ["**/*"], tmp_path / ".ret/evidence")
    finally:
        # Remove the junction entry only; never recurse into its target.
        assert junction.is_junction() and junction.parent.resolve() == tmp_path.resolve()
        junction.rmdir()
    assert (target / "file.txt").read_bytes() == b"synthetic"


def test_real_exclusive_lock_returns_sanitized_readonly_verification_failure(
    project: Path, bundle: Path
) -> None:
    import ctypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateFileW.argtypes = [
        ctypes.c_wchar_p,
        ctypes.c_ulong,
        ctypes.c_ulong,
        ctypes.c_void_p,
        ctypes.c_ulong,
        ctypes.c_ulong,
        ctypes.c_void_p,
    ]
    kernel.CreateFileW.restype = ctypes.c_void_p
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    before = {path.name: path.read_bytes() for path in bundle.iterdir()}
    handle = kernel.CreateFileW(str(project / "dist/sample.txt"), 0x80000000, 0, None, 3, 0, None)
    assert handle != ctypes.c_void_p(-1).value, "Synthetic exclusive lock could not be acquired"
    try:
        result = CliRunner().invoke(app, ["verify", str(bundle), "--root", str(project)])
        assert result.exit_code == 4
        assert "Traceback" not in result.output and str(project) not in result.output
    finally:
        kernel.CloseHandle(handle)
    assert {path.name: path.read_bytes() for path in bundle.iterdir()} == before
