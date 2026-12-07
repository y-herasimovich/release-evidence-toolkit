"""Read-only evidence verification; never runs commands, including Git."""

from pathlib import Path

from ret.domain.models import Evidence
from ret.domain.paths import project_root
from ret.errors import OperationError, VerificationError
from ret.evidence.artifacts import hash_artifact
from ret.evidence.bundle import load_evidence, load_manifest, read_document, sums_text


def verify_bundle(bundle: Path, root: Path) -> Evidence:
    evidence = load_evidence(bundle)
    manifest = load_manifest(bundle)
    if manifest.artifacts != evidence.artifacts:
        raise VerificationError("Artifact manifest contradicts evidence.json.")
    if read_document(bundle / "SHA256SUMS") != sums_text(evidence.artifacts):
        raise VerificationError("SHA256SUMS contradicts recorded artifacts.")
    try:
        root = project_root(root)
        for artifact in evidence.artifacts:
            current = hash_artifact(root, artifact.path)
            if current != artifact:
                raise VerificationError(
                    f"Artifact '{artifact.path}' has changed (size or SHA-256 mismatch)."
                )
    except OperationError as exc:
        raise VerificationError(str(exc)) from exc
    return evidence
