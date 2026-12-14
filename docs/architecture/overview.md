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

Hardening keeps schema 1 and the sequential architecture. A thread-safe CaptureBudget
is allocated once per workflow and shared with command drainers. Retention stops at
2 MiB across streams/checks; draining and scheduling continue. JSON escaping reserves
up to six bytes per retained raw byte; document generation independently enforces
32 MiB. This is a focused capture bound, not a fully streaming metadata architecture.

Process ownership begins while SIGINT is deferred around Popen. The acquired handle,
POSIX group, streams and workers are cleaned in finally. Nonblocking pipe reads permit
bounded worker stopping even if an escaped process retains a pipe. Expected cleanup
errors are recorded alongside the primary outcome. Known scalar conversions are
normalized inside the YAML loader; filesystem helpers normalize expected OS errors.
Unexpected programming defects are not blanket-converted into ordinary input errors.

Windows compatibility keeps those boundaries. Portable device-component validation
does not call the deprecated platform-dependent reserved-path helper. Artifact
stability compares Windows ctime within each accessor and identity/size/mtime across
accessors. Git owns a temporary ordinary exclusion file through a context manager.
Command output has a closed set of explicit text encodings with diagnostic byte
escaping, while CLI text wrappers use local UTF-8. Windows process waits use bounded
poll intervals with a single monotonic deadline; POSIX group ownership is unchanged
behind an explicit type-checkable platform branch. No Job Object or v0.2 subsystem
was introduced. See windows-hardening.md in the development documentation for the
stable findings and verification scope.
