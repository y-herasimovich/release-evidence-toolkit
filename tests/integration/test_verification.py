import json
from pathlib import Path

import pytest

from ret.errors import VerificationError
from ret.evidence.bundle import load_evidence, publish
from ret.reporting import json_report, markdown_report
from ret.verification import verify_bundle


@pytest.mark.parametrize("filename", ["evidence.json", "artifacts.json", "SHA256SUMS"])
def test_missing_bundle_files_are_rejected(project: Path, bundle: Path, filename: str) -> None:
    (bundle / filename).unlink()
    with pytest.raises(VerificationError):
        verify_bundle(bundle, project)


@pytest.mark.parametrize(
    "payload",
    [
        "{",
        '{"schema_version":1,"schema_version":1}',
        '{"schema_version":NaN}',
        '{"schema_version":99}',
    ],
)
def test_malformed_evidence_is_rejected(project: Path, bundle: Path, payload: str) -> None:
    (bundle / "evidence.json").write_text(payload, encoding="utf-8")
    with pytest.raises(VerificationError):
        verify_bundle(bundle, project)


@pytest.mark.parametrize("change", ["duplicate", "traversal", "mismatch", "version"])
def test_manifest_invariants_are_verified(project: Path, bundle: Path, change: str) -> None:
    path = bundle / "artifacts.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if change == "duplicate":
        manifest["artifacts"] *= 2
    elif change == "traversal":
        manifest["artifacts"][0]["path"] = "../outside.txt"
    elif change == "mismatch":
        manifest["artifacts"][0]["sha256"] = "0" * 64
    else:
        manifest["schema_version"] = 2
    path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(VerificationError):
        verify_bundle(bundle, project)


def test_checksum_file_must_agree_with_manifest(project: Path, bundle: Path) -> None:
    (bundle / "SHA256SUMS").write_text("invalid\n", encoding="utf-8")
    with pytest.raises(VerificationError, match="SHA256SUMS"):
        verify_bundle(bundle, project)


def test_contradictory_readiness_is_rejected(project: Path, bundle: Path) -> None:
    path = bundle / "evidence.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["status"] = "failed"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(VerificationError, match="schema"):
        verify_bundle(bundle, project)


def test_reporting_is_deterministic_and_does_not_claim_verification(bundle: Path) -> None:
    evidence = load_evidence(bundle)
    assert json_report(evidence) == (bundle / "evidence.json").read_text(encoding="utf-8")
    assert markdown_report(evidence) == (bundle / "report.md").read_text(encoding="utf-8")
    assert "does not verify current files" in markdown_report(evidence)


def test_verification_never_starts_processes(
    project: Path, bundle: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import subprocess

    def forbidden(*args, **kwargs):
        raise AssertionError("Evidence verification must never execute commands")

    monkeypatch.setattr(subprocess, "Popen", forbidden)
    assert verify_bundle(bundle, project).status == "passed"


def test_publish_refuses_an_existing_run_directory(bundle: Path) -> None:
    from ret.errors import OperationError

    evidence = load_evidence(bundle)
    before = (bundle / "evidence.json").read_bytes()
    with pytest.raises(OperationError, match="overwrite"):
        publish(evidence, bundle.parent)
    assert (bundle / "evidence.json").read_bytes() == before


@pytest.mark.parametrize("filename", ["evidence.json", "artifacts.json"])
@pytest.mark.parametrize("version", [None, True, 1.0, "1"])
def test_explicit_integer_evidence_version_is_required(
    project: Path, bundle: Path, filename: str, version: object
) -> None:
    path = bundle / filename
    data = json.loads(path.read_text(encoding="utf-8"))
    if version is None:
        del data["schema_version"]
    else:
        data["schema_version"] = version
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(VerificationError):
        verify_bundle(bundle, project)


def test_contradictory_command_exit_code_is_rejected(project: Path, bundle: Path) -> None:
    path = bundle / "evidence.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["checks"][0].update(type="command", exit_code=7)
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(VerificationError):
        verify_bundle(bundle, project)


def test_failed_readiness_can_still_have_consistent_integrity(project: Path, bundle: Path) -> None:
    path = bundle / "evidence.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["checks"][0]["status"] = "failed"
    data["status"] = "failed"
    path.write_text(json.dumps(data), encoding="utf-8")
    assert verify_bundle(bundle, project).status == "failed"


def test_publication_failure_cleans_temporary_bundle(
    bundle: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ret.errors import OperationError

    evidence = load_evidence(bundle).model_copy(update={"run_id": "0" * 32})
    original = Path.write_text

    def denied(self, *args, **kwargs):
        if self.name == "report.md":
            raise OSError("synthetic storage failure")
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "write_text", denied)
    with pytest.raises(OperationError):
        publish(evidence, bundle.parent)
    assert not list(bundle.parent.glob(".pending-*"))
    assert not (bundle.parent / ("run-" + "0" * 32)).exists()
