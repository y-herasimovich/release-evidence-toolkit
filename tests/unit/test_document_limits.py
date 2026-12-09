from pathlib import Path

import pytest

from ret import reporting
from ret.errors import OperationError
from ret.evidence.bundle import load_evidence, publish


def test_document_limit_does_not_leave_partial_bundle(
    bundle: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    evidence = load_evidence(bundle).model_copy(update={"run_id": "a" * 32})
    before = {p.name: p.read_bytes() for p in bundle.iterdir()}
    monkeypatch.setattr(reporting, "MAX_DOCUMENT_BYTES", 100)
    with pytest.raises(OperationError, match="document exceeds"):
        publish(evidence, bundle.parent)
    assert not (bundle.parent / ("run-" + "a" * 32)).exists()
    assert not list(bundle.parent.glob(".pending-*"))
    assert {p.name: p.read_bytes() for p in bundle.iterdir()} == before
