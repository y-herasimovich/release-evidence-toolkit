# v0.1.0 publication preparation

Checkpoint: 14 December 2026, Europe/Warsaw. This continues the native Windows
candidate based on original revision `368f8655ec4466e9a03e37229bccb152b7a640f2`.
The work remains in scope for v0.1.
The exact final commit and backup hashes belong in the local finalization record.
This document makes no claim that GitHub hosting or remote CI has been enabled.
The later [external review register](external-review.md) records the Linux results
for this baseline, the original publication hold, and the remediation scope.

## Review and verification scope

Before this follow-up, all 81 publication files matched the saved final Windows
candidate, all 321 manifest-listed evidence files matched, and all 31 recorded
environment package versions matched. The earlier complete Windows result remains
238 passed/13 skipped. No historical evidence was moved, deleted or normalized.

An independent read-only review of the uncommitted runtime/tests found no Critical
or Important findings. Its Minor configuration-schema wording finding was resolved:
existing schema-1 configurations remain valid, while old RET readers reject the new
optional `output_encoding` field. Runtime and test bytes were unchanged by this
publication-preparation follow-up. The [Windows register](windows-hardening.md)
records the implemented correctness changes and retained limits.

The current native coverage run collected 251 tests: **236 passed, 15 skipped,
zero failures, errors or warnings**. Thirteen skips are POSIX-specific. Two existing
symlink tests skipped because the current Windows token cannot create symlinks.
No Windows settings or test assertions were weakened. JUnit output was not generated;
the local recorder saves counts without collecting a hostname.

Post-change Linux/macOS runtime results remain pending. WSL distribution enumeration
failed and no usable Linux runner was established. Static mypy targets and configured
CI do not establish OS runtime results. Lack of a runner does not expand feature scope.

## Statement and branch coverage

Coverage.py 7.18.0 measured `src/ret` in the pytest process and its threads.
Spawned Python processes are not instrumented; this includes module-entrypoint,
some CLI and real-signal probes. Those tests still execute, but their child-process
lines do not contribute to these percentages. No new exclusions or artificial
threshold were introduced to improve the result. Coverage.py's default exclusions
account for three existing lines.

| Scope | Covered statements | Statement coverage | Covered branches | Branch coverage |
| --- | ---: | ---: | ---: | ---: |
| All runtime modules | 924 / 1,014 | 91.12% | 210 / 252 | 83.33% |
| Process execution | 149 / 181 | 82.32% | 28 / 44 | 63.64% |
| Configuration | 132 / 142 | 92.96% | 26 / 34 | 76.47% |
| CLI | 95 / 107 | 88.79% | 11 / 12 | 91.67% |
| Reporting | 46 / 46 | 100% | 14 / 14 | 100% |
| Verification | 22 / 22 | 100% | 8 / 8 | 100% |

Coverage.py's combined statement/branch percentage is 89.57%; it is distinct from
statement coverage. Per-module missing lines/branches are in the local JSON report.
Unexecuted POSIX paths and subprocess-only execution limit interpretation. These
measurements identify review targets; they do not prove correctness or substitute
for the real cancellation, integrity and failure-behavior tests.

The development extra includes coverage. From an activated local environment:

```sh
python -m coverage run -m pytest
python -m coverage report
python -m coverage json
```

Configuration places output under ignored `.ret/coverage`. Each new formal validation
should use a fresh evidence directory and pytest basetemp/cache overrides, preserving
earlier evidence. RET-032 remains Implemented pending broader gap review and a
justified threshold policy. See [Coverage.py execution documentation](https://coverage.readthedocs.io/en/latest/commands/cmd_run.html).

## Dated dependency advisory audit

pip-audit 2.10.1 queried the PyPI advisory service on 14 December 2026 for the exact
31 installed third-party packages, including runtime dependencies, development/build
tools, coverage and pip. The unpublished local RET package was excluded from advisory
queries; its third-party dependencies were included. Only public package names and
versions were sent. Source, configuration, local paths and raw logs were not uploaded.

The initial audit identified one distinct advisory in local pip 26.1.2:
[CVE-2026-13346 / GHSA-qwm4-qh6w-59xr](https://github.com/advisories/GHSA-qwm4-qh6w-59xr).
The service returned two equivalent records for that advisory. Local project and
audit-tooling pip were upgraded to 26.2. Runtime RET dependencies were unchanged.
The final strict audit returned **0 known vulnerabilities, 0 skipped packages,
31 packages checked, exit 0**. This dated result does not certify future resolutions,
unreported vulnerabilities, third-party binaries or unrelated environments.

To repeat without installing audit dependencies into RET's environment, use a
separate project-local virtual environment. First export names/versions from RET's
activated environment; do not export editable checkout paths or environment values:

```python
from importlib.metadata import distributions
from pathlib import Path

destination = Path(".ret/reviewed-environment.txt")
destination.parent.mkdir(exist_ok=True)
packages = sorted(
    (item.metadata["Name"], item.version)
    for item in distributions()
    if item.metadata["Name"].lower() != "release-evidence-toolkit"
)
destination.write_text(
    "".join(f"{name}=={version}\n" for name, version in packages), encoding="utf-8"
)
```

Create `.ret/advisory-tools` with `python -m venv`, then use its interpreter
(`.ret/advisory-tools/Scripts/python.exe` on Windows, `.ret/advisory-tools/bin/python`
on POSIX) for the following commands:

```sh
python -m pip --isolated install --index-url https://pypi.org/simple "pip>=26.2" "pip-audit==2.10.1"
python -m pip_audit -r .ret/reviewed-environment.txt --no-deps --disable-pip --strict --vulnerability-service pypi --format json --output .ret/dependency-audit.json
```

These are online advisory queries. A nonzero exit, skipped package, unavailable
service or stale cached result must be reported explicitly. Never use `--fix`
without reviewing the dependency change. [pip-audit documentation](https://pypi.org/project/pip-audit/)
defines the pinned-input and exit-code behavior. CI action pinning and a maintained
development lock remain RET-031 work; this audit does not complete them.

## Publication privacy and external review isolation

The preflight inspects the complete intended nonignored Git tree and every stored
Git object, including unreachable blobs, without printing matched values. It checks
secret/key patterns, personal paths, account/SID/host markers, unexpected binaries,
generated evidence and excluded development artifacts. Six initial matches were
reviewed as three deliberate synthetic privacy-test markers, also present in one
stored blob. No unresolved sensitive finding remained in that scan. Heuristics and
manual review do not prove complete absence of secrets or proprietary material.

Historical ignored validation evidence can contain real host metadata. Git ignore
does not restrict an AI assistant's filesystem access. Before external AI review:

1. Finish reviewing and committing the intended source tree, then verify the backup
   and publication inventory. Exclude `.ret`, environments, caches, build outputs,
   transfer bundles, raw logs and JUnit reports.
2. Provision an access-isolated review environment containing only the reviewed
   committed tree/history. Do not mount or attach the original workspace or its
   ignored evidence. A worktree sharing an accessible parent is not an access boundary.
3. Give the review session only that isolated source workspace. Confirm its file
   inventory and access boundary before allowing external AI tools to inspect it.
4. Leave historical evidence in place. Moving, deleting, exporting or uploading it
   requires separate authorization. Uploading the reviewed repository also requires
   explicit authorization; this plan does not perform it.

## Local finalization and backup

Review the final diff and verification evidence. Use the existing
repository-local author identity.
Require a clean nonignored working tree before creating a repository backup.

For an external transfer, create a distinct bundle from the reviewed committed
`main` ref. Preserve previous private backups in place.

```powershell
New-Item -ItemType Directory -Force .ret/transfer | Out-Null
$stamp = (Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssfffZ')
$bundle = Join-Path .ret/transfer "RET-final-$stamp.bundle"
if (Test-Path -LiteralPath $bundle) { throw 'Backup destination already exists.' }
git bundle create $bundle refs/heads/main
git bundle verify $bundle
git bundle list-heads $bundle
Get-FileHash -LiteralPath $bundle -Algorithm SHA256
```

Check each Git exit code before relying on the following step. Add only named,
separately approved release tags to the command. Verify every advertised ref against
that allowlist and verify the included object inventory in an empty repository as
described in the [transfer procedure](offline-transfer.md). Record the resulting
SHA-256 and keep older full backups private. The hash detects transfer changes.

## GitHub publication procedure and remaining gates

The first hosted regression run is planned for an initially private GitHub
repository. Creation, upload and public visibility each follow the maintainer's
authorization.

1. Create the intended empty private GitHub repository without generated starter commits.
   Confirm its owner, name, visibility and actual remote URL.
2. Recheck the approved publication commit/history and privacy inventory. With
   explicit authorization, publish only `refs/heads/main` and separately approved
   release tags by name. Avoid mirror and all-branches pushes. Keep local bundles,
   tool refs, intermediate snapshots, the workspace and diagnostic artifacts private.
3. Run and inspect the configured OS/Python CI matrix. Record failures and platform
   gaps honestly; configuration alone is not a pass. Update support claims from
   actual results. Keep installed-wheel matrix work in RET-036.
4. Before public intake, configure and verify the intended disclosure route,
   GitHub Private Vulnerability Reporting. Its availability for public
   repositories is documented by GitHub. `SECURITY.md` should describe a working
   route only after verification. Review retained Actions logs and artifacts
   before changing visibility.
5. Decide release/tag/package publication separately after reviewing the committed
   artifacts. No registry release is implied by version 0.1.0 in package metadata.

The foundation can be externally reviewed with disclosed limitations. A current
private-disclosure route and explicit publication authorization remain hosting gates.
Windows descendants, hostile filesystem races, signatures, full platform coverage
and the wider engineering backlog remain accurately disclosed future work.
