"""Special files must be rejected before attempting potentially blocking reads."""

import os
from pathlib import Path

import pytest

from ret.checks import run_check
from ret.config import VersionMatchCheck, load_configuration
from ret.errors import ConfigurationError, VerificationError
from ret.evidence.bundle import read_document


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="POSIX FIFO behavior")
def test_readers_reject_fifos_instead_of_waiting_for_writers(tmp_path: Path) -> None:
    fifo = tmp_path / "synthetic.fifo"
    os.mkfifo(fifo)
    with pytest.raises(ConfigurationError, match="regular file"):
        load_configuration(fifo)
    with pytest.raises(VerificationError, match="regular file"):
        read_document(fifo)
    check = VersionMatchCheck(id="version", type="version-match", path=fifo.name)
    assert run_check(check, tmp_path, "0.1.0", ".ret/evidence").status == "error"
