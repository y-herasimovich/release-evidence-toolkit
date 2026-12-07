# Architecture and boundaries

RET is an offline-capable Python 3.12+ CLI. Typer translates input and exit codes;
it is absent from business modules. Pydantic owns closed configuration and evidence
models. PyYAML only parses trusted configuration with safe loading.

Data flow: YAML → validated models → stable dependency graph → sequential checks
→ streamed artifact hashes → evidence models → atomic bundle publication → JSON
and Markdown. Verification parses evidence and recalculates referenced files from
an explicitly selected root. Reporting reads existing evidence without running checks.

Components: `config` parses and validates; `domain` contains graph, paths and models;
`execution` manages child processes and workflow state; `checks` dispatches built-ins;
`git` reads bounded repository state; `evidence` discovers, hashes and serializes;
`verification` validates existing bundles; `reporting` renders results; `errors`
defines actionable error categories. No network client, server, database or account.

Check states: passed, failed, skipped, error, timed_out, cancelled. Run states:
passed, failed, error, cancelled. Operational errors dominate ordinary failures;
cancellation dominates all other outcomes. Failed/timed-out/skipped checks imply
failed readiness. Every result has aware UTC timestamps and a monotonic duration.

Bundles use a unique run directory, built in a temporary sibling then renamed.
Artifact files remain in the project. SHA-256 provides consistency against recorded
values, not origin authentication. Concurrent hostile filesystem mutation is outside
the security boundary; see the security model and evidence specification.
