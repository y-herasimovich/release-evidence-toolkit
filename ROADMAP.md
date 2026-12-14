# Roadmap

## v0.1 — implemented foundation

Schema-1 configuration/evidence, all six initial checks, sequential dependencies,
bounded output, timeouts, best-effort Ctrl+C cancellation, artifact integrity,
JSON/Markdown, CLI, tests, packaging and cross-platform CI configuration.
Local verification results are recorded in docs/development/session-report.md.
The historical audit and selected v0.1 hardening resolutions are preserved in
docs/development/audit-findings.md and docs/development/hardening-report.md. The
complete 36-task backlog, including unimplemented work, is in docs/development/backlog.md.
The focused Windows v0.1 compatibility work is recorded separately in
docs/development/windows-hardening.md; it does not begin v0.2 development.

## Planned releases (not implemented)

| Version | Scope | Main challenge |
| --- | --- | --- |
| 0.2 | Extended checks and environment policies | Useful checks without unsafe implicit execution |
| 0.3 | Parallel execution, retries, explicit cancellation | Windows Job Objects and deterministic state transitions |
| 0.4 | Evidence comparison and local history | Schema compatibility and retention |
| 0.5 | HTML reports | Escaping untrusted metadata |
| 0.6 | Plugin architecture | Versioning and a clear execution trust boundary |
| 0.7 | Dependency/license evidence, SBOM | SPDX/CycloneDX accuracy and provenance |
| 0.8 | CI adapters, SARIF and integration formats | Portable path and exit-code contracts |
| 0.9 | Signing/provenance attestations | Key management, verification policy and trust roots |
| 1.0 | Stable formats and compatibility commitments | Migration tooling and platform validation |

Follow-up work: stronger race-resistant filesystem access, Windows process-tree
termination, configurable environment allowlists, configuration/evidence schema
compatibility fixtures and broader wheel install checks across operating systems.

Non-goals: hosted accounts, a database server, distributed execution, replacing Git,
build systems, package managers or CI/CD, and claiming authenticity from unsigned hashes.
