# RET v0.1.0 development report

Development date: 2026-12-07, Europe/Warsaw. The selected computer is Linux, with
Python 3.12.14 and Git 2.56.1. The user approved `/workspace/RET` because the requested
Windows `S:\Projects\RET` directory was not mounted. No Windows execution is claimed.

## Implemented functionality

All five CLI commands are executable: init, validate, run, verify and report. Six
built-ins cover commands, required files, forbidden paths, exact version text,
artifact existence and Git cleanliness. Stable sequential dependency ordering
detects missing references/cycles and propagates failed prerequisites as skips.

Commands use argv without an implicit shell, minimal inherited environment, timeouts,
bounded opt-in output capture and best-effort Ctrl+C cancellation. Release failures,
configuration failures, operational errors, skipped results and integrity failures
have distinct records and documented exit codes. Capture defaults to off.

Artifacts are discovered with output exclusion and link/traversal rejection, then
stream-hashed with before/after change detection. Each run publishes a fresh JSON,
Markdown, artifact manifest and SHA256SUMS bundle. Verification is read-only and
never runs commands. Existing evidence can be reported as JSON or Markdown.

## Architecture and repository layout

The decisions and trade-offs are in `docs/decisions/0001-foundation.md`. The system
is local-first, Python 3.12+, strictly versioned, sequential and based on referenced
artifacts rather than implicit copying. Typer is confined to CLI input/output;
models and execution are independently testable. Shared domain models do not depend
on configuration parsing. Unsigned hashes provide integrity comparison, not authenticity.

```
src/ret/
  cli.py, __main__.py
  config/        # strict schema-1 YAML and graph validation
  domain/        # common models, graph, portable paths
  checks/        # protocol and six built-ins
  execution/     # processes and sequential workflow
  evidence/      # discovery, streamed hashes, atomic publication
  verification/  # read-only bundle and artifact checks
  reporting/     # pure JSON and Markdown renderers
  git/           # bounded, restricted repository state
  errors/        # typed failure categories
tests/{unit,integration}/
examples/{sample-project,configurations}/
docs/{architecture,decisions,specification,security,development}/
.github/{workflows,ISSUE_TEMPLATE}/
```

Fixtures are generated in temporary directories by tests/conftest.py rather than
stored as redundant static fixture files. Captured streams live in evidence.json;
empty logs/checks directories are not created. AGENTS.md preserves development,
isolation, privacy, testing, Git and documentation requirements for later sessions.

## Actual local verification results

| Check executed | Observed result |
| --- | --- |
| `python -m pytest -q` | 124 passed, 1 skipped |
| Skip | Windows batch-file resolution test; Linux host |
| `ruff format --check .` | Passed |
| `ruff check .` | Passed |
| `mypy` (strict source checking) | Passed, 20 source files |
| `python -m build` | Source archive and wheel built successfully, wheel built from sdist |
| Archive inspection | CLI, type marker and Apache license present; no .venv/.ret/.git contents |
| Separate wheel environment | Installed wheel, import location checked, `pip check` passed |
| Installed CLI version/help | Passed, reports ret 0.1.0 |
| Installed CLI validate/run | Six sample checks passed |
| Installed CLI verify | One artifact verified; recorded readiness PASSED |
| Installed CLI JSON/Markdown report | Both generated successfully without rerunning checks |
| Modified synthetic artifact copy | Verification returned 4 and reported hash/size mismatch |
| Read-only verification/reporting | Bundle bytes unchanged before and after the operations |
| Privacy inspection of sample evidence | No absolute project path in generated evidence |

The suite covers malformed and unsafe YAML, duplicate IDs/keys, unsupported/missing
schema versions, invalid timeouts, dependency graphs, file/version checks, glob
deduplication and recursion, Unicode/spaces, traversal, links, special files, inaccessible
files, large streamed hashes, concurrent mutation, bounded stdout/stderr, missing
executables, nonzero exits, timeouts, cancellation, POSIX descendants, manifest
contradictions, atomic publication failure cleanup, stable reporting, exit codes and
temporary synthetic Git worktrees. It requires no network after dependency installation.

Package outputs (local, unpublished):

- `dist/release_evidence_toolkit-0.1.0-py3-none-any.whl`
- `dist/release_evidence_toolkit-0.1.0.tar.gz`

## Working CLI and evidence example

From the project directory on this computer:

```sh
.venv/bin/ret validate --config examples/sample-project/release.yaml
.venv/bin/ret run --config examples/sample-project/release.yaml
.venv/bin/ret verify examples/sample-project/.ret/evidence/run-0fb1da4293dc4818b70d0662bda77ce6 --root examples/sample-project
.venv/bin/ret report examples/sample-project/.ret/evidence/run-0fb1da4293dc4818b70d0662bda77ce6
```

The actual inspected bundle is
`examples/sample-project/.ret/evidence/run-0fb1da4293dc4818b70d0662bda77ce6/`.
It records six passed checks and the following synthetic artifact:

```
path: dist/sample.txt
size: 31 bytes
sha256: dc50d9f5ba48b88fb7eb0e627e89269bbb66eae2bc42d76554dbb65441a48586
```

The sample is intentionally not an independent Git worktree, so its Git state is
reported unavailable with reason not_worktree_root. Git recording/check behavior
is exercised using temporary synthetic repositories. Generated bundles and test
environments are ignored and remain local; they are not included in package archives.

## Git and repository state

Local main branch, configured with the supplied repository-local author identity.
The session left global Git configuration unchanged. The entries below use
the original session's commit identifiers and subjects. The commit dates
recorded in Git are the actual dates from that session.

1. `72f271e` — feat: establish typed configuration and release workflow specification
2. `5ba82b4` — feat: execute release checks and publish verifiable evidence bundles
3. The commit containing this report — docs: document the foundation and configure cross-platform CI

Final delivery checks inspect the tracked/untracked state and commit metadata again.
Local environments, build outputs
and evidence are ignored. No remote is configured; nothing has been pushed, uploaded,
published or deployed. CI has been configured, not run remotely.

## Known limitations and unresolved work

No local failures remained in the checks above. Windows/macOS and Python 3.13/3.14
behavior remains unverified until the configured CI matrix actually runs. Windows
process-tree termination is incomplete; POSIX children can escape by creating sessions.
Filesystem safety is not protection against hostile concurrent path swaps, hard links
or mounts. Interrupted finalization and power loss do not guarantee durable bundles.

Captured output may contain secrets; no redaction guarantee exists. Commands run
with the user's permissions. Only the documented minimal environment is inherited;
tools requiring extra settings need a reviewed wrapper. Evidence/configuration are
version 1 only, with no migrations, signing or trust infrastructure. Integrity success
can accompany failed readiness and does not authenticate authors or verify report.md.
The full boundaries are in docs/security/model.md and docs/specification/evidence.md.

Recommended next tasks: run the existing OS/Python CI matrix when remote work is
authorized, improve Windows child-process cleanup, introduce reviewed environment
allowlists, add schema compatibility fixtures and expand release check coverage.
Parallelism, HTML, plugins, SBOM, comparison/history and signing remain roadmap items.
