"""Pure, deterministic renderers for existing evidence."""

import json
from collections.abc import Iterable
from io import StringIO

from ret.domain.limits import MAX_DOCUMENT_BYTES
from ret.domain.models import Evidence
from ret.errors import OperationError

_CONTROL_ESCAPES = {code: f"\\x{code:02x}" for code in (*range(32), *range(127, 160))}
_JSON_ESCAPES = {code: f"\\u{code:04x}" for code in range(127, 160)}


def terminal_text(value: str) -> str:
    """Encode controls in untrusted fields; renderers add their own layout separately."""
    return value.translate(_CONTROL_ESCAPES)


def _bounded_text(chunks: Iterable[str]) -> str:
    output = StringIO()
    size = 0
    for chunk in chunks:
        size += len(chunk.encode("utf-8"))
        if size > MAX_DOCUMENT_BYTES:
            raise OperationError(
                "Generated document exceeds 32 MiB; reduce metadata or artifact count."
            )
        output.write(chunk)
    return output.getvalue()


def canonical_json(value: object) -> str:
    encoder = json.JSONEncoder(ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)

    def chunks() -> Iterable[str]:
        for chunk in encoder.iterencode(value):
            # C0 is already escaped by JSON; escape DEL/C1 without changing parsed values.
            yield chunk.translate(_JSON_ESCAPES)
        yield "\n"

    return _bounded_text(chunks())


def json_report(evidence: Evidence) -> str:
    return canonical_json(evidence.model_dump(mode="json"))


def markdown_text(value: str) -> str:
    # Render untrusted names, paths and summaries as plain text in Markdown.
    value = terminal_text(value)
    for character in "\\`*_{}[]<>()#+.!|":
        value = value.replace(character, "\\" + character)
    return value


def markdown_report(evidence: Evidence) -> str:
    lines = [
        "# Release Evidence Report",
        "",
        f"Project: {markdown_text(evidence.project.name)}",
        "",
        f"Version: {markdown_text(evidence.project.version)}",
        "",
        f"Overall status: **{evidence.status.upper()}**",
        "",
        f"Run: {evidence.run_id}",
        "",
        f"Started (UTC): {evidence.started_at.isoformat()}",
        "",
        f"Finished (UTC): {evidence.finished_at.isoformat()}",
        "",
        "## Checks",
        "",
    ]
    for check in evidence.checks:
        lines.append(
            f"- [{check.status.upper()}] {markdown_text(check.id)}: {markdown_text(check.summary)}"
        )
    lines.extend(["", "## Artifacts", ""])
    lines.extend(
        f"- {markdown_text(item.path)} ({item.size} bytes), SHA-256: {item.sha256}"
        for item in evidence.artifacts
    )
    if not evidence.artifacts:
        lines.append("No artifacts recorded.")
    if evidence.errors:
        lines.extend(["", "## Operational errors", ""])
        lines.extend(
            f"- {markdown_text(error.code)}: {markdown_text(error.message)}"
            for error in evidence.errors
        )
    lines.extend(
        [
            "",
            "## Integrity",
            "",
            "Artifact hashes were recorded at run time. This report does not verify current files.",
            "",
            "Run `ret verify BUNDLE --root PROJECT` to verify referenced artifacts.",
            "",
            "Hashes do not authenticate the evidence author or prevent coordinated tampering.",
            "",
        ]
    )
    return _bounded_text(("\n" if index else "") + line for index, line in enumerate(lines))
