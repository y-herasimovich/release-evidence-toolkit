"""Pure, deterministic renderers for existing evidence."""

import json

from ret.domain.models import Evidence


def canonical_json(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n"


def json_report(evidence: Evidence) -> str:
    return canonical_json(evidence.model_dump(mode="json"))


def markdown_text(value: str) -> str:
    # Render untrusted names, paths and summaries as plain text in Markdown.
    for character in "\\`*_{}[]<>()#+.!|":
        value = value.replace(character, "\\" + character)
    return value.replace("\r", " ").replace("\n", " ")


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
    return "\n".join(lines)
