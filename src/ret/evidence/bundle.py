"""Canonical evidence publication and bounded, non-executing evidence parsing."""

import json
import shutil
import tempfile
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from ret.domain.limits import MAX_DOCUMENT_BYTES
from ret.domain.models import Artifact, ArtifactManifest, Evidence
from ret.domain.paths import reject_links
from ret.errors import OperationError, VerificationError
from ret.reporting import canonical_json, json_report, markdown_report


def sums_text(artifacts: list[Artifact]) -> str:
    """GNU-compatible unescaped SHA256SUMS, forward-slash relative paths."""
    return "".join(f"{item.sha256}  {item.path}\n" for item in artifacts)


def publish(evidence: Evidence, output: Path) -> Path:
    reject_links(output)
    temporary: Path | None = None
    try:
        documents = {
            "evidence.json": json_report(evidence),
            "artifacts.json": canonical_json(
                ArtifactManifest(schema_version=1, artifacts=evidence.artifacts).model_dump(
                    mode="json"
                )
            ),
            "SHA256SUMS": sums_text(evidence.artifacts),
            "report.md": markdown_report(evidence),
        }
        if any(len(value.encode("utf-8")) > MAX_DOCUMENT_BYTES for value in documents.values()):
            raise OperationError(
                "Evidence document exceeds 32 MiB; reduce captured output or artifact count."
            )
        output.mkdir(parents=True, exist_ok=True)
        destination = output / f"run-{evidence.run_id}"
        if destination.exists():
            raise OperationError("Evidence destination already exists; refusing to overwrite.")
        temporary = Path(tempfile.mkdtemp(prefix=".pending-", dir=output))
        for name, value in documents.items():
            (temporary / name).write_text(value, encoding="utf-8", newline="\n")
        temporary.rename(destination)
        temporary = None
        return destination
    except OSError as exc:
        raise OperationError(
            "Cannot publish evidence; check output access and available storage."
        ) from exc
    finally:
        if temporary is not None:
            shutil.rmtree(temporary)


def read_document(path: Path) -> str:
    try:
        reject_links(path)
        if not path.is_file():
            raise VerificationError("Evidence document must be an accessible regular file.")
        with path.open("rb") as stream:
            raw = stream.read(MAX_DOCUMENT_BYTES + 1)
        if len(raw) > MAX_DOCUMENT_BYTES:
            raise VerificationError("Evidence document exceeds 32 MiB.")
        return raw.decode("utf-8")
    except (OSError, UnicodeError, OperationError) as exc:
        raise VerificationError(
            "Cannot read evidence document; check missing files, encoding and links."
        ) from exc


def strict_json(value: str) -> str:
    def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, item in pairs:
            if key in result:
                raise ValueError("Duplicate JSON key.")
            result[key] = item
        return result

    def reject_constant(value: str) -> None:
        raise ValueError("Non-finite JSON number.")

    try:
        json.loads(value, object_pairs_hook=unique, parse_constant=reject_constant)
        return value
    except (ValueError, RecursionError) as exc:
        raise VerificationError(
            "Malformed JSON evidence; duplicate keys and non-finite numbers are forbidden."
        ) from exc


def load_evidence(bundle: Path) -> Evidence:
    try:
        return Evidence.model_validate_json(strict_json(read_document(bundle / "evidence.json")))
    except ValidationError as exc:
        raise VerificationError("Invalid evidence schema or inconsistent check outcomes.") from exc


def load_manifest(bundle: Path) -> ArtifactManifest:
    try:
        return ArtifactManifest.model_validate_json(
            strict_json(read_document(bundle / "artifacts.json"))
        )
    except ValidationError as exc:
        raise VerificationError(
            "Invalid artifact manifest; paths must be relative, sorted and unique."
        ) from exc
