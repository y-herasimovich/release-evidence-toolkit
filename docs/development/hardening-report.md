# RET v0.1.0 hardening report

Session date: 9 December 2026, Europe/Warsaw. Actual repository: `/workspace/RET`.
This report describes local uncommitted changes based on audited commit
`815c8f503c4f1172765e63cd399ddfad5e42f844` (the original audited revision).
It does not claim a new Git revision,
published package, remote CI pass, Windows checkout or approved final export.
This is the historical hardening-session snapshot. A later final-review or transfer
manifest must record any subsequently created commits and exported HEAD separately.

## 1. Executive summary and separate verdicts

**Overall: READY WITH DOCUMENTED LIMITATIONS for the Linux v0.1 foundation.**

| Assessment | Verdict and scope |
| --- | --- |
| P0 blocker remediation | READY on the tested Linux/Python 3.12.14 environment: A01–A03 originals and RET-001–005 regressions passed |
| Linux foundation | READY WITH DOCUMENTED LIMITATIONS: selected capture/terminal hardening verified, with retained trust/resource boundaries |
| Cross-platform readiness | NOT READY for a verified Windows/macOS claim; native runs, Job Objects and wider Python matrix remain unverified/planned |
| Privacy/publication | READY WITH DOCUMENTED LIMITATIONS for the reviewed source set; actual publication/export still requires user review and clean meaningful commits; no new remote or upload is authorized |

The conclusion uses independently installed-wheel reproductions, real signals and
observed child state, code review of ownership/error boundaries, resource probes,
schema compatibility and a focused publication scan. Passing tests alone is not the
basis. The complete historical audit and its NOT READY verdict are not rewritten;
audit-findings.md preserves all twelve findings and their resolution/deferment.

## 2. Initial repository state

HEAD exactly matched the audited revision. main was the only branch; no tags or
remotes existed. The working tree was clean. The full previous audit report was
available and read; reproductions did not need to be reconstructed from a missing
report. No differences from the audited source baseline were found before editing.
The supplied repository-local author settings were preserved; no global settings
were read or changed. Linux, Python 3.12.14 and Git 2.56.1 were observed. No mapping
to the proposed Windows `S:\Projects\RET` directory has been established.

## 3. Implemented fixes and design choices

RET-001/004: process ownership now covers startup, wait, drain and finally cleanup.
SIGINT is deferred while acquiring handles/starting workers and during bounded
cleanup; a repeated request remains cancellation. POSIX termination targets only
the group started by RET. The direct child is reaped, and nonblocking pipe readers
can stop even if an escaped session retains a descriptor. Expected cleanup failures
are safe diagnostic codes alongside the primary outcome, not silent replacements.
A previously passed command becomes error if cleanup fails. An original nonzero,
timeout or cancellation is preserved. Git inspection propagates cancellation rather
than silently continuing into release checks. No process-name termination was added.

RET-002: known numeric/timestamp scalar conversion exceptions are normalized inside
the YAML loader, with explicit invalid timestamp/boolean checks. SafeLoader, key
uniqueness, alias/anchor prohibition and 1 MiB input cap remain. Model programming
defects are not broadly hidden. Scalar values and invalid check-type values are not
dumped in these diagnostics; validation never starts a subprocess.

RET-003: common path inspection/resolution and root access normalize expected OS
failures, including overlong/invalid/inaccessible inputs. Existing artifact/hash/read
boundaries retain safe relative context. Execution errors return 3; verification
input/integrity errors return 4; invalid configuration returns 2. Invalid Unicode
paths are rejected before serialization. Existing verification/reporting remain
read-only. This is not race-resistant handle access or a filesystem sandbox.

RET-006 and focused A04 remediation: each default workflow owns a thread-safe 2 MiB
raw-byte capture budget across all command stdout/stderr. Existing per-stream limits
still apply. After exhaustion, pipes keep draining and checks keep their actual
outcomes; existing output_truncated and summary fields disclose truncation. JSON
string escaping needs at most 12 MiB for these retained bytes. Document renderers
check a separate 32 MiB limit incrementally while collecting output. This is a focused
v0.1 guard, not a new fully streaming metadata architecture or an artifact-count limit.

RET-008: untrusted human fields encode C0/DEL/C1 as visible ASCII escapes before
Markdown escaping. Generated line layout and normal Unicode remain readable. JSON
escapes C0/DEL/C1 without changing parsed values, including retained output. This
prevents the tested ESC/ANSI/OSC/C1 presentation effects; it is not secret redaction
or a complete Unicode spoofing defense. No raw terminal-control probes were printed
to the interactive terminal.

## 4. Files changed

The complete 31-path change set is listed at the end of this report. Runtime changes
are restricted to execution/capture, expected input errors, document limits and safe
presentation, plus the necessary Git cancellation propagation. Tests and affected
documentation account for the remainder. No v0.2 feature was added.

## 5. A01–A05 remediation matrix

| Finding | Original observed behavior | New independent installed-wheel behavior | Regression identifiers | Exit / verification / remaining limit |
| --- | --- | --- | --- | --- |
| A01 | SIGINT during draining returned 130 with an ordinary descendant alive | Same reproduction returns 130 with the ordinary same-group descendant no longer running, no traceback | test_real_sigint_terminates_owned_descendants; test_sigint_during_startup_acquires_handle_before_cleanup; test_sigint_during_publication_leaves_no_partial_final_bundle; timeout/normal/nonzero/cleanup-failure lifecycle tests | 130; cancelled evidence where check execution has started; escaped sessions/Windows descendants remain outside termination guarantee |
| A02 | Tagged bad integer or oversized integer raised ValueError/traceback, exit 1 | Original integer cases plus float/timestamp cases return sanitized configuration error for validate and run | test_yaml_scalar_errors_are_sanitized_configuration_errors; test_validate_and_run_input_contract; strengthened no-execution tests | 2; no evidence or command execution for invalid configs; unexpected programming defects still propagate |
| A03 | Overlong root raised raw OSError, disclosed absolute path, exit 1 | Same 300-character component returns sanitized verification failure; no traceback or absolute input path | test_verification_root_failures_are_read_only_and_sanitized; test_permission_failures_are_translated_at_filesystem_boundaries; test_invalid_bundle_path_has_no_traceback_or_absolute_path | 4; successful/modified/missing artifact cases still return 0/4/4; hostile path swaps remain excluded |
| A04 | Six 1 MiB NUL captures expanded to about 36 MiB JSON, exit 3 and no bundle | Six check outcomes preserved; 2 MiB retained; four checks disclose truncation; evidence written and verified | test_run_budget_preserves_outcomes_and_publishes_evidence; test_capture_exhaustion_preserves_failure_and_dependency_skip; test_combined_stream_budget_does_not_stop_pipe_draining; test_document_limit_does_not_leave_partial_bundle | run 0, verify 0 for original probe; failed check still returns 1 after exhaustion; large noncapture metadata can still hit document limits |
| A05 | ESC/C1/OSC-capable project name emitted raw terminal instructions | Markdown and JSON contain no raw tested controls; Unicode stays readable, JSON values round-trip, bundle bytes unchanged | test_report_controls_are_visible_and_json_is_faithful; test_reporting_starts_no_commands_and_leaves_bundle_unchanged | report 0 for both formats; terminal safety is not redaction |

The installed wheel was confirmed to import from `.ret/hardening/wheel-env`, not an
editable-source fallback. Original A01, A02, A03, A04 and A05 probes were repeated
outside pytest using synthetic cases and real signals. Detailed machine results are
local ignored artifacts under `.ret/hardening/reproductions/`.

## 6. Regression verification details

New lifecycle tests send real POSIX signals during waiting, draining, repeated cleanup
interruption, handle acquisition and publication. They independently check actual
owned PIDs and clean fixture processes in finally even on assertion failure. Linux
zombies count as terminated, not as executing children; RET reaps its direct child,
while grandchild reaping belongs to their adopted parent. An unrelated process and
the caller's signal handler survive a normal owned cleanup test. An injected cleanup
failure retains timed_out and records both termination/reap diagnostics. Unexpected
wait defects still trigger cleanup and then propagate, rather than being hidden.

The end-to-end CLI matrix checks exact 0, 1, 2, 3, 4 and 130 outcomes, output category,
absence of unexpected traceback/absolute path diagnostics, and evidence when applicable.
Both validate and run cover malformed scalars, YAML syntax, schema version and valid
input. The no-execution unit test forbids Popen, uses an absolute marker and changes
cwd; a separate real CLI validate test confirms the marker is never created.

Filesystem tests include long/missing/file roots, invalid bundle paths, deterministic
permission failures at resolve/stat/open/traversal, existing symlink rejection,
successful verification and missing/modified artifacts. Verification and report tests
compare bundle bytes before/after. Output tests exercise 16 stdout/stderr-heavy checks,
six control-byte expansion checks, Unicode, exhausted-budget failures/dependency skips,
existing per-stream caps and publication failure without a partial final directory.

## 7. Full automated test results

Executed after the final source/test changes:

```sh
.venv/bin/pytest -q --junitxml=.ret/hardening/tests.xml
```

**186 collected: 185 passed, 0 failed, 0 errors, 1 skipped, 0 warnings.**
Duration: 17.497 seconds in JUnit, 17.50 seconds in pytest's summary.
The skip is the existing Windows batch-file resolution test on this Linux host.
No POSIX lifecycle test skipped. The audit-only JUnit hostname field was removed
from the delivered local test artifact, not from RET source or historical data.

## 8. Coverage and advisory status

coverage and pytest-cov are unavailable in the existing and fresh environments.
No line/branch percentages are claimed and no new global tools were installed.
pip-audit/current advisory data are also unavailable locally. No external vulnerability
scan or clean-vulnerability claim was made. RET-032/033 remain Planned.

## 9. Static analysis and review

Ruff lint and format checks passed. Strict mypy passed all 22 runtime Python files.
Runtime dependency requirements and the minimum Python 3.12 requirement are unchanged.
The code diff was reviewed for process ownership, narrow exception translation,
schema compatibility, resource-budget sharing and trust boundaries. No new network,
telemetry, plugin loader, parallel execution, signing or backend code was introduced.

## 10. Package builds and resource observations

Both wheel and source distribution built successfully with isolated build environments
and existing cached wheels, using PIP_NO_INDEX=1. Artifacts are local review outputs:

- `.ret/hardening/dist/release_evidence_toolkit-0.1.0-py3-none-any.whl`
- `.ret/hardening/dist/release_evidence_toolkit-0.1.0.tar.gz`

The source archive includes this report and the complete backlog. The wheel contains
the runtime package, metadata and type/license markers, not development documentation.
Both exclude .git, virtual environments, caches, generated evidence and fixture
repositories. Wheel source bytes and type/license markers were inspected. These uncommitted-tree builds
are not published release artifacts or a replacement for a committed Git handoff.

Representative installed-wheel runs on this Linux host:

| Workload | Recorded checks / produced bytes | Retained decoded UTF-8 bytes | Truncated checks | evidence.json bytes | Child max RSS KiB | Run seconds | run / verify |
| --- | --- | --- | --- | --- | --- | --- | --- |
| NUL expansion | 6 / 6,291,456 | 2,097,152 | 4 | 12,586,351 | 61,420 | 0.867 | 0 / 0 |
| Combined ASCII stdout/stderr | 16 / 33,554,432 | 2,097,152 | 15 | 2,105,353 | 35,376 | 2.738 | 0 / 0 |
| Unicode output | 6 / 11,010,048 | 2,097,152 | 6 | 2,100,722 | 42,416 | 0.745 | 0 / 0 |

Each workload used a separate driver process; Linux resource.getrusage(RUSAGE_CHILDREN)
reports the observed child maximum RSS. These are representative measurements, not
universal bounds or controlled performance benchmarks. The original audit's NUL
probe observed 109,192 KiB and failed publication; this probe succeeded. Allocation
between stdout/stderr and timings may vary. A UTF-8 byte cutoff can produce replacement
characters; decoded re-encoding is not a universal raw-budget measurement. Other
metadata, traversal and model allocations remain outside a universal heap bound.

## 11. Fresh installed-wheel and end-to-end verification

A new `.ret/hardening/wheel-env` installed the built wheel and its runtime dependencies
offline from copied cached wheels. pip check reported no broken requirements. Import
origin was verified inside that environment. All five commands, version/help and
both report formats worked. Original integrity verified with 0; a modified synthetic
artifact returned 4; evidence bytes were unchanged by verification/reporting.

The shipped example was copied to an ignored isolated directory and run with the
installed CLI: six configured checks passed, one artifact was recorded and verified,
and both report formats succeeded. Its local example bundle is:
`.ret/hardening/installed-sample/.ret/evidence/run-018fd7b8c2444867a096d015a26d9e9a/`.
Git clean/dirty behavior remains covered by the full suite's synthetic repositories;
the sample itself is not a standalone Git worktree. No existing example evidence or
source artifacts were overwritten by these probes.

## 12. Focused security and privacy check

The final check inspects all changed/new publication files, fixtures and documentation,
all historical Git objects/blobs, ignored/untracked categories and generated synthetic
evidence. No credential/private-key/token patterns, personal-user paths, unintended
real personal data, customer/proprietary references or unexpected publication binaries
were found. Approved development project paths remain intentional. Existing Git
author identity remains in its approved metadata/configuration locations, not copied
into new fixtures or reports. Heuristic scanning is not a proof of complete absence.

Observed scan scope: 70 publication-tree files, all 31 changed/new paths, 103 historical
objects (61 blobs, 39 trees, 3 commits), and six generated reproduction evidence files.
Git fsck passed. Original object/ref/configuration hashes remain intact, with no staged
paths or new RET commits. The scan enumerated 10,489 ignored development files at that
point; later build outputs can change this count without changing the publication set.

Ignored development material includes environments, dependency/native wheels, caches,
synthetic evidence, signal-test PID files and a disposable transfer-test bundle. These
are explicitly outside the publication tree. Generated probes contain only synthetic
output. Raw control probes were captured and summarized safely, not printed. No file,
repository content or dependency inventory was uploaded. No remote was configured.
Third-party binary/cache contents were classified as excluded development material,
not certified as authored source or universally secret-free redistribution assets.

## 13. Remaining limitations

Windows descendants are not owned by Job Objects; native Windows/macOS/Python 3.13/3.14
have not run here. Detached/escaped POSIX sessions remain outside RET termination;
workers stop and diagnose unclosed pipes, but RET does not claim to kill escaped
processes. SIGTERM/power loss and hostile filesystem swaps are not hardened. Repeated
SIGINT is handled during process cleanup; it is not a new cross-platform cancellation
protocol for every possible filesystem failure. Metadata/artifact-count streaming,
full Unicode spoof protection, retries, plugins, HTML, SBOM, signing, a server and
deployment integrations remain unimplemented. Evidence is unsigned; hashes do not
authenticate its author. Captured values may still contain secrets.

A06 chronology/Git-state consistency, A07 scaling, A08 pinned supply-chain inputs and
A09 disclosure contact remain open/planned. The fixed findings are recorded separately,
not removed from history. No claim is made that every audit observation is resolved.

## 14. Complete backlog status

backlog.md preserves all 36 original records, including identifier, priority, status,
problem/scope, acceptance criteria, dependencies, complexity and related finding.
RET-001, 002, 003, 004, 005, 006 and 008 are Verified for the stated Linux scope only
after tests and installed-wheel probes. The other 29 remain Planned. RET-007 is not
claimed complete by the focused output-bound change; RET-021 is not claimed complete
by the necessary Git cancellation propagation.

## 15. Git state and exact proposed commit groups

At the time of this report, `main` was at original revision
`815c8f503c4f1172765e63cd399ddfad5e42f844`, with three commits, no tags and
no remotes. All hardening changes remained unstaged and uncommitted.
The session left the existing commits and their timestamps intact.

The session proposed these two groups for the changes:

1. `fix: harden v0.1 process execution, validation and reporting` — all changed/new
   files under src/ and tests/. This keeps the coupled capture/lifecycle interfaces
   and their regressions together in an executable commit.
2. `docs: record v0.1 hardening verification and offline transfer` — all changed/new
   Markdown files, including the complete backlog, historical register, this report,
   transfer instructions and affected user/security/specification guides.

No global Git settings or remote repositories were changed during this session.

## 16. Windows/macOS verification status

Only Linux/Python 3.12.14 was executed. Native Windows process trees, console signals,
junctions, locks and executable selection remain unverified. macOS aliases/normalization
and process behavior remain unverified. Existing CI configuration is not a remote
pass. No new platform support claim, requirement downgrade or system setting change
was introduced by hardening.

## 17. Offline repository transfer procedure

offline-transfer.md documents creating/verifying an all-refs Git bundle only after
the hardening changes are committed and approved. It preserves committed history,
branches, tags and metadata; it excludes uncommitted/untracked/ignored files, local
Git configuration and environments. A bundle of current refs would omit this work.

Git bundle/verify/direct fetch/checkout were tested on a disposable synthetic fixture:
two branches and one tag, commit hashes/metadata and committed VERSION all matched;
the destination configured no remote. No actual RET repository bundle was exported.
The future Windows procedure uses a new empty directory and an unused unborn
bootstrap branch, then fetches branch/tag refs directly from the saved bundle. The
recipe test was Linux-only, not native Windows validation. No whole-workspace archive,
push, upload, publication or Windows filesystem write occurred.

## 18. Publication assessment and next step

The selected P0 defects and near-term A04/A05 cases are remediated on Linux with
independent evidence. The foundation is ready for review with the documented limits.
It is not a committed/public release yet, and no final bundle represents these
uncommitted changes. Review the diff before exporting the reviewed revision.
External export and publication require separate authorization. Native
platform verification and remaining audit tasks should follow the preserved backlog.

### Exact changed/new paths

- `CHANGELOG.md`
- `README.md`
- `ROADMAP.md`
- `SECURITY.md`
- `docs/architecture/overview.md`
- `docs/development/audit-findings.md`
- `docs/development/backlog.md`
- `docs/development/hardening-report.md`
- `docs/development/offline-transfer.md`
- `docs/security/model.md`
- `docs/specification/cli.md`
- `docs/specification/configuration.md`
- `docs/specification/evidence.md`
- `src/ret/checks/__init__.py`
- `src/ret/cli.py`
- `src/ret/config/__init__.py`
- `src/ret/domain/limits.py`
- `src/ret/domain/paths.py`
- `src/ret/evidence/bundle.py`
- `src/ret/execution/capture.py`
- `src/ret/execution/process.py`
- `src/ret/execution/workflow.py`
- `src/ret/git/__init__.py`
- `src/ret/reporting/__init__.py`
- `tests/integration/test_capture_and_terminal.py`
- `tests/integration/test_hardening_contract.py`
- `tests/integration/test_process_lifecycle.py`
- `tests/unit/test_configuration.py`
- `tests/unit/test_document_limits.py`
- `tests/unit/test_git_cancellation.py`
- `tests/unit/test_hardening_process.py`
