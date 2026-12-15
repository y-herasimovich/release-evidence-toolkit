# External review and remediation for v0.1.0

The independent review of original revision `efea0bf0bc4656ac1737a0aa7fe553f5923e410f` on
14 December 2026 concluded **NOT READY**. EXT-01 was the technical hold. EXT-12
was the project's hosting gate. The original review remains in local evidence.

The reviewer ran native Linux on Python 3.12.14. The baseline suite reported
246 passed and five Windows-only skips, with zero failures, errors or warnings.
Ruff, strict mypy, wheel and sdist builds, and fresh-wheel checks passed.
Coverage was 91.03% statements and 82.94% branches in the test process and threads.
These results apply to the reviewed revision. The remediation has a separate
native Windows run. The maintainer selected GitHub Actions in an initially private
repository for the remaining cross-platform runtime verification.

| Finding | Severity | Remediation and remaining work |
| --- | --- | --- |
| EXT-01 | High | Bound Git inspection to local metadata and the selected worktree for snapshots and `git-clean`. Regression coverage includes invalid nested metadata, ignored children, ordinary and linked worktrees, unborn repositories, clean and dirty states, and Git's native ownership refusal under its synthetic test condition. |
| EXT-02 | Medium | A pending startup interrupt takes priority over a launch failure. Windows tests exercise the shared deferral path and native launches. Real POSIX delivery for the modified tree awaits a Linux run. |
| EXT-03 | Medium | Normalize the confirmed malformed numeric and Unicode YAML cases before model validation. Both CLI commands have failure and positive control coverage. |
| EXT-04 | Low | Deferred. Artifact existence and collection apply different literal-name rules. WIN-001 and RET-018. |
| EXT-05 | Low | Deferred. Broader chronology, Git state and status consistency checks remain open. RET-009, RET-016 and RET-023. |
| EXT-06 | Low | Deferred privacy follow-up. Arbitrary extra field names and dependency references can still appear in diagnostics. Constrain echoed identifiers and locations without claiming universal redaction. RET-002, RET-005 and RET-008. |
| EXT-07 | Low | Implemented. The regression changes the inode only after the actual file stream closes and confirms the injection occurred. It passed on native Windows with Python 3.13.14 and 3.14.4. Removing the final identity comparison in a disposable copy made the test fail. Hosted CI verification of the fix is pending. RET-011 and RET-032. |
| EXT-08 | Low | Deferred. Use otherwise valid documents for the remaining duplicate-key parser regressions. RET-002, RET-005, RET-023 and RET-032. |
| EXT-09 | Low | Transfer procedure now allowlists main and separately approved tags, with explicit ref and object inventory verification. The earlier private backup contains two tool refs and an extra snapshot. It remains intact. RET-035. |
| EXT-10 | Low | Configuration specification now states the leading ASCII alphanumeric and 79-character suffix rule. Accepted IDs retain the existing grammar. |
| EXT-11 | Low | Deferred. Pin reviewed CI action and toolchain inputs. RET-031 and RET-033. |
| EXT-12 | Low | Open hosting gate. The maintainer selected GitHub Private Vulnerability Reporting. Enable and verify the route before public intake. RET-035. |
| EXT-13 | Informational | Deferred. Recursive discovery can repeat work before deduplication. RET-017 and RET-020. |

The [original backlog](backlog.md) and [Windows findings](windows-hardening.md)
retain their original scope. Native Windows coverage of a shared code path does
not establish POSIX signal delivery. The scope of publication is the reviewed
branch and explicitly approved release tags. Hosting and any external transfer
require separate authorization.

## CI test portability

The second CI run exposed a separate test failure on hosted Windows. The Unicode
usage-error test assumed the installed console launcher was beside the interpreter.
The test now looks up the interpreter's scripts directory via `sysconfig` and fails
explicitly if the installed launcher is missing or resolves outside that directory.
The module and installed console variants still exercise Unicode usage errors with
ASCII stream settings. Both variants passed in a Windows Python 3.13.14 virtual
environment and in an isolated standard Windows Python 3.14.4 installation, where
the launcher resides under `Scripts`. Hosted verification of the fix is pending.
