# Windows v0.1.0 compatibility register

This focused correctness milestone follows the native validation of the original main revision
368f8655ec4466e9a03e37229bccb152b7a640f2. It does not start v0.2 or erase the
historical audit/hardening reports. The initial Windows suite collected 186 tests:
106 passed, 23 failed, 44 errored, 13 skipped, with 228 warnings. Its complete local
report remains under `.ret/windows-validation/run-20261209T075327665Z/` unchanged.

The new evidence is under `.ret/windows-hardening/run-20261209T123758175Z/`, including
the implementation plan, each RED/GREEN command, full original-outcome classification,
final verification, independent installed-wheel probes and readiness verdicts. Those
ignored local files are not included in clones or distributions. Tests and specifications
in this repository provide the reproducible public contract.

## Original result classification

All 21 wildcard-related failures and all 44 setup errors share WIN-001. A shared
`dist/**/*` fixture prevented later CLI, verification, capture and reporting assertions
from running. One independent failure was WIN-002 (unchanged-file hashing); one was
WIN-003 (Git clean). They are not 67 independent runtime defects. All 228 warnings
were `DeprecationWarning` from `PureWindowsPath.is_reserved()` at paths.py:20.
The 13 Windows skips were legitimate POSIX-specific signal/group/FIFO cases, including
eight real POSIX lifecycle cases. New Windows console/junction/sharing tests do not
replace or remove those POSIX regressions.

The first post-fix full run exposed four fixture failures: a UTF-8 evidence file was
decoded using the host default; two Unicode JSON fixtures were written using that
default; and a subprocess helper decoded UTF-8 CLI usage output as cp1251, causing a
reader-thread warning and then an assertion error. Explicit fixture encodings repair
these assumptions without changing their content/control/exit-code assertions.
The first new case-sensitivity fixture also tried to create case-only aliases on
a case-insensitive filesystem; distinct filenames now exercise case-sensitive glob
matching without assuming two such aliases can coexist.

Sandbox denial of Python-created temporary directories was a separate validation
environment problem. Native approvals were used; no ACL, security policy or sandbox
settings were changed. Those failures do not count as RET regressions.

## Stable findings and reconciliation

| ID | Previous report label | Root cause and affected components | Fix and regression coverage | Related backlog |
| --- | --- | --- | --- | --- |
| WIN-001 | W01; all 228 warnings | Glob operators reached a Windows literal-name reserved check; paths/config/discovery | Explicit portable device-component rules, separate literal/glob operator policy; test_portable_globs plus existing discovery ordering/dedup/output/link tests; deprecations tested as errors | RET-014/015/020; case aliases remain RET-018 |
| WIN-002 | W02 | Windows path and handle ctime can have different meanings; artifact hashing | Cross-accessor identity/size/mtime plus per-accessor Windows ctime stability, full POSIX ctime; test_artifact_stability covers empty/large/space/Unicode, same-size writes, identity/replacement and read faults | RET-010/011 |
| WIN-003 | W04 | Git for Windows 2.56.0 refuses `core.excludesFile=nul`; Git inspection | Owned temporary closed regular exclusion file; literal exclusion of only its exact in-worktree path; cancellation precedence over cleanup errors; no trust/config overrides; test_git_portability and original clean/dirty/ancestor tests | RET-014/022/036 |
| WIN-004 | W05 | Legacy redirected CLI encoding and unconfigured child output; CLI/process/config/fixtures | Local UTF-8 CLI wrappers before top-level parsing, optional closed-set output_encoding, generated Python stdio policy, visible invalid-byte escapes with summary; test_output_encoding/test_cli_encoding and original A04/A05 | RET-005/006/008/022/036 |
| WIN-005 | W03 | Runtime os.name guard did not narrow unavailable POSIX APIs for Windows mypy | Explicit sys.platform termination boundary; strict native mypy and existing owned cleanup/cancellation tests | RET-014 |
| WIN-006 | A01 additional Windows observation | Blocking Windows wait deferred Python SIGINT until timeout | Short waits sharing a monotonic deadline; test_windows_cancellation dedicated-console wait/drain tests, plus existing normal/timeout/error cleanup cases | RET-001/004/012/021 |
| WIN-007 | Validation-handling incident | An ad hoc direct diagnostic printed raw Git ownership stderr; RET runtime already returned only safe state | Capture baseline Git stderr, classify the entire known ownership message, use a synthetic JUnit host label, realistic synthetic domain/account/spaced-path recorder regressions; runtime non-disclosure regression | RET-005/008/035 |

WIN-007 did not originate in RET's normal CLI or evidence serialization. Its fix is
at the validation recorder/capture boundary. Opted-in arbitrary command output is
still not redacted by RET. Neither diagnostic hygiene nor terminal-control escaping
is a comprehensive secret-redaction guarantee. No actual private diagnostic values
are copied into tracked tests or documentation.

## Metadata semantics and guarantees

Python documents Windows ctime as deprecated creation time during the transition
to a distinct birth-time field, with filesystem-dependent precision. The actual
CPython 3.13.14 path-stat implementation copies birthtime into ctime; handle fstat
can retain the filesystem ChangeTime. This is a semantic mismatch, not a reason to
disable mutation checks. The new implementation compares like with like and keeps
observed changes within each accessor significant. See the [evidence contract](../specification/evidence.md).

Primary references: [Python stat semantics](https://docs.python.org/3.13/library/os.html#os.stat_result),
[CPython 3.13.14 path-stat implementation](https://github.com/python/cpython/blob/v3.13.14/Modules/posixmodule.c),
and [CPython Windows stat/fstat issue](https://github.com/python/cpython/issues/157671).
The issue concerns another reported build; the local regression and source inspection
establish this milestone's Python 3.13.14 behavior rather than inferring it from that issue.

Same-size content changes with observable metadata changes and file identity swaps
are rejected. An OS-blocked Windows replacement is recorded as a sharing limitation,
not as a successful completed swap. Metadata restoration, missing identity data,
filesystem precision and hostile races remain outside a race-free snapshot guarantee.

## Verification scope and remaining limits

Focused RED/GREEN tests were executed natively on Windows 10 x64 with Python 3.13.14
and Git 2.56.0.windows.2. The final complete report records actual full-suite, packaging,
installed-wheel, original-reproduction and privacy results; readiness is not inferred
from these focused tests alone. Default legacy stream tests and explicit UTF-8 tests
are separate. The whole suite is not launched under forced UTF-8. No warnings are
globally suppressed and no meaningful assertions or original regressions were removed.

Post-change Linux runtime tests have not run. Historical Linux results apply to the
earlier tree only. Cross-target typechecking, when recorded, is static analysis, not
Linux runtime verification. macOS remains unverified. The broader OS/Python matrix,
Windows Job Objects, complete descendant cleanup, alias/case-collision policy and
hostile-race defenses remain open. No user/global Git configuration, Windows console
code page, arbitrary environment propagation, remote, upload or publication was added.

Windows cancellation responsiveness is improved within the current architecture;
it is not full RET-012 or RET-021 completion. Only RET's actual Popen-owned child is
terminated. A venv launcher can leave its Python payload and further descendants
alive. Detached POSIX sessions remain outside RET group ownership as before.

Console test fixtures observe RET's wait/drain phase before sending the isolated
event. Synthetic sleepers receive a release-file request and have bounded self-exit;
cleanup never reopens an exited payload's numeric PID. A fault-injected reused PID
keeps an unrelated synthetic guard alive. A wait payload may already have been
terminated, while surviving drain descendants acknowledge cooperative release.

## Publication-preparation follow-up, 14 December 2026

A fresh independent read-only review found no Critical or Important implementation
findings. Its Minor schema-version wording finding was resolved in the configuration
specification: existing schema-1 input remains accepted, while older readers reject
the new optional field. No runtime or test bytes changed during this follow-up.

The coverage-enabled native run collected 251 tests: 236 passed, 15 skipped, zero
failures, errors or warnings. Two symlink-creation privilege skips supplement the
13 POSIX skips; they do not replace the earlier recorded native link tests.
[Publication preparation](publication-preparation.md) records the dated coverage,
advisory results and remaining public-review gates. The earlier complete native
report and all historical evidence remain preserved separately.
