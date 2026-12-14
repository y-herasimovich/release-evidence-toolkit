# Release Evidence Toolkit (RET)

RET runs explicit release checks and records which checks ran, their outcomes, and
the SHA-256 integrity of the associated artifacts. Local-first, no server or account.
Python 3.12+; Apache-2.0. This independent project is in its v0.1.0 foundation milestone.

RET complements Git, CI and build systems. It does not deploy software, host a service
or authenticate release authors. Unsigned hashes detect inconsistencies against a
record; someone able to replace both the record and files can replace both hashes.

Install from this checkout (no package registry release is claimed):

```sh
python -m venv .venv
# POSIX:
. .venv/bin/activate
# Windows PowerShell instead: .venv\Scripts\Activate.ps1
python -m pip install .
ret --version
```

Run the included synthetic project using only Python and RET:

```sh
ret validate --config examples/sample-project/release.yaml
ret run --config examples/sample-project/release.yaml
# Use the run directory printed above:
ret verify examples/sample-project/.ret/evidence/run-<id> --root examples/sample-project
ret report examples/sample-project/.ret/evidence/run-<id>
ret report examples/sample-project/.ret/evidence/run-<id> --format json
```

`ret init` creates a commented `release.yaml`, refusing to overwrite an existing
file. Add the VERSION and LICENSE files it checks, then `ret validate` and `ret run`.
Validation never executes commands. Run commands only from reviewed, trusted configs.

```yaml
schema_version: 1
project:
  name: synthetic-release
  version: "0.1.0"
checks:
  - id: version
    type: version-match
    path: VERSION
  - id: build
    type: command
    depends_on: [version]
    command: [python, build.py]
    timeout_seconds: 120
    capture_output: false
artifacts: [dist/**/*]
output:
  directory: .ret/evidence
```

Supported checks: command, required-file, forbidden-file, version-match,
artifact-exists and git-clean. Dependencies run sequentially in stable order;
failed prerequisites skip dependent checks. Independent checks continue.
The project root defaults to the configuration's directory; `ret run --root PATH`
selects another containing root. Paths are relative to that root, not the current shell.

Artifact patterns such as `dist/**/*` support `*`, `?`, character classes and whole
`**` segments on Windows as well as POSIX. Literal file/output paths still reject
wildcards. Windows device names, traversal, links and junctions remain unsupported.

A run generates a fresh directory with `evidence.json`, `artifacts.json`,
`SHA256SUMS` and `report.md`. Evidence records outcomes, UTC times, durations,
artifact paths/sizes/hashes, configuration digest and available Git state. Artifacts
remain in the project; provide their root explicitly to verification. No source
artifacts or old bundles are overwritten. Captured logs, when enabled, are inline
in evidence.json rather than redundant separate files.

| Exit | Meaning |
| --- | --- |
| 0 | Operation succeeded; for run, all checks passed |
| 1 | Release checks failed, timed out or skipped |
| 2 | Invalid configuration or CLI usage |
| 3 | Operational, process-start, artifact-collection or evidence-write error |
| 4 | Evidence/schema/integrity verification failed |
| 130 | Ctrl+C cancellation |

`ret verify` returning 0 confirms integrity consistency, not release readiness.
It prints the recorded readiness separately. `ret report` reads evidence without
rerunning checks or checking current artifacts. `--output FILE` creates a new file;
existing files are never overwritten by reporting.

Commands use argument lists, no implicit shell, a minimal environment and a timeout.
Output is discarded unless capture is explicitly enabled, then bounded per stream.
Across all command checks, retained stdout and stderr also share a **2 MiB raw-byte
budget per run**. Exhaustion keeps draining and executing checks; evidence sets
`output_truncated: true` and explains truncation in the check summary. This reserves
at most 12 MiB for JSON-escaped captured string content within the 32 MiB document
limit. Other metadata and large artifact sets still have their own document limits.
Captured output may contain sensitive data; no redaction guarantee is made. Paths
reject traversal, unsupported Windows names, symlinks and junctions. RET is not a
sandbox or a defense against hostile concurrent filesystem changes. On Windows,
timeout/cancellation terminates only the direct child; descendants may survive.
On POSIX, RET cleans its owned process group through waiting, draining and bounded
cleanup, including Ctrl+C. Detached/escaped sessions remain outside this guarantee.
Human reports visibly encode C0/DEL/C1 controls; JSON escapes them while preserving
parsed values and readable Unicode. Terminal safety does not redact secrets.

RET writes UTF-8 evidence files and CLI text, including redirected reports, without
changing Windows console settings. Captured command output defaults to UTF-8. For
a tool that emits another supported encoding, set `output_encoding`, for example
`output_encoding: cp1251` on that command check. RET sets Python child stdio to the
declared encoding; other tools retain their own encoding behavior. Invalid bytes
are retained as visible byte escapes and disclosed in the check summary. RET does
not guess a program's encoding. See the [encoding policy](docs/specification/configuration.md).

Hashing compares identity, size and modification time across path/handle observations.
Windows creation/change-time fields are compared within each accessor; POSIX ctime
also participates across observations. These checks detect observable changes, not
race-free snapshots. Stop writers and verify again before release. Windows waits
check for cancellation at short intervals, but only RET's direct child is terminated;
a virtual-environment launcher can leave its Python payload running as a descendant.

Current limits: no parallelism/retries, plugins, signed evidence, HTML, copying of
artifacts or automatic migrations. Ctrl+C is best effort; abrupt termination may
leave an incomplete temporary directory. Version comparison is exact stripped UTF-8
text, not semantic-version ordering. Every declared artifact pattern must match.
Git checks apply only at explicit worktree roots and honor repository ignore rules.
Invalid local Git metadata produces an unavailable snapshot and an operational
error for `git-clean`. Linked worktrees and repositories without a first commit
are supported.

See [configuration](docs/specification/configuration.md),
[evidence contract](docs/specification/evidence.md),
[architecture](docs/architecture/overview.md),
[decisions](docs/decisions/0001-foundation.md),
[security boundaries](docs/security/model.md), [contributing](CONTRIBUTING.md),
[platform status](docs/development/platforms.md), [roadmap](ROADMAP.md),
and [actual session results](docs/development/session-report.md).
The initial results are historical; see the [hardening report](docs/development/hardening-report.md),
[audit findings](docs/development/audit-findings.md), [36-task backlog](docs/development/backlog.md),
[CLI error contract](docs/specification/cli.md), and
[offline Git transfer procedure](docs/development/offline-transfer.md) for the current state.
The [Windows compatibility register](docs/development/windows-hardening.md) separates
native Windows results from historical Linux results and unverified macOS behavior.
The dated [publication preparation review](docs/development/publication-preparation.md)
records current coverage, dependency auditing, public-review gates and evidence isolation.
The [external review register](docs/development/external-review.md) records the
reviewed baseline, its publication verdict and the follow-up fixes.

Licensed under [Apache-2.0](LICENSE).
