# RET development backlog

The [external review register](external-review.md) tracks EXT-01 through EXT-13
alongside the original 36 tasks and the Windows findings below.

Preserved from the 9 December 2026 audit of original commit 815c8f503c4f1172765e63cd399ddfad5e42f844.
This record was created during the subsequent hardening session; it does not invent issue dates or external tickets.
Titles, problem/scope, acceptance criteria, dependencies and complexity preserve all 36 original tasks.
The original seven Verified records refer to Linux/Python 3.12.14 hardening.
Dated Windows and publication-preparation updates below have their own narrower
scope; the full platform matrix remains unverified. See hardening-report.md and
publication-preparation.md for the corresponding evidence.

Allowed statuses: Planned, In progress, Implemented, Verified, Blocked, Deferred. S/M/L/XL are relative complexity, not elapsed-time estimates.

| Identifier / Priority | Status | Title | Problem and proposed scope | Acceptance criteria | Dependencies | Complexity | Related finding |
| --- | --- | --- | --- | --- | --- | --- | --- |
| RET-001 / P0 | Verified | Protect process cleanup across drain cancellation | A01 leaves live children after Ctrl+C; move ownership/cleanup across wait, joins and exceptional exits | Real SIGINT during wait and every drain stage returns 130 and leaves no ordinary same-group child alive; timeout still works | None | M | A01 |
| RET-002 / P0 | Verified | Normalize YAML constructor failures | A02 bypasses config errors; translate safe scalar conversion failures without input dumps | Invalid !!int, oversized integers and malformed scalar tags exit 2 with actionable text and no traceback; validation executes nothing | None | S | A02 |
| RET-003 / P0 | Verified | Close filesystem error boundaries | A03 leaks raw exceptions/paths; normalize path/stat/resolve/read failures consistently | Too-long, missing, denied and invalid roots produce documented codes and sanitized diagnostics, without changing bundles | None | M | A03 |
| RET-004 / P0 | Verified | Add real cancellation lifecycle tests | Existing interruption test mocks only wait; exercise external signals and actual descendant PIDs | Tests cover signal during startup/wait/drain/finalize and independently prove child cleanup; no leaked fixture processes | RET-001 | M | A01 |
| RET-005 / P0 | Verified | Add CLI error-contract matrix | Error categories are incompletely tested; exercise parser/filesystem boundaries end to end | Table-driven subprocess tests assert codes 0–4/130, stdout/stderr and absence of unexpected traceback for supported errors | RET-002, RET-003 | M | A01–A03 |
| RET-006 / P1 | Verified | Enforce run-wide capture budgets | A04 accumulates outputs across checks; define total bytes and explicit overflow behavior | Many checks cannot exceed a documented retention budget; truncation is explicit and successful check outcomes remain available | None | M | A04 |
| RET-007 / P1 | Planned | Stream evidence publication | Full model/string copies expand memory; design bounded serialization with atomic finalization | Representative large artifacts/check sets have measured bounded overhead, no partial final directory, and equivalent deterministic schema | RET-006 | L | A04 |
| RET-008 / P1 | Verified | Make report terminal output safe | A05 permits terminal controls; encode controls for display while preserving defined JSON semantics | ESC/OSC/C0/C1 probes cannot manipulate terminal output; Markdown escaping and Unicode readability remain correct | None | S | A05 |
| RET-009 / P1 | Planned | Strengthen evidence consistency invariants | A06 permits impossible record combinations; specify chronology and Git/result constraints | Out-of-run timestamps and contradictory Git/exit states fail schema validation; existing valid schema-1 fixtures stay readable or incompatibility is versioned | None | M | A06 |
| RET-010 / P1 | Planned | Design race-resistant file access | Current path checks precede open; define per-platform handle/reparse protections | Controlled path-swap probes cannot escape chosen root on supported platforms, or unsupported cases fail with explicit boundary documentation | Platform APIs available | L | A11 |
| RET-011 / P1 | Planned | Define artifact snapshot stability | Concurrent writers can change files after hashing; define stable snapshot/reverification policy | Tests cover replace/rename/same-size mutation and permission changes; reports accurately state what time/identity was verified | RET-010 | M | A11 |
| RET-012 / P1 | Planned | Add Windows process-tree ownership | Direct-child kill leaves descendants; evaluate Job Objects and console semantics | Native Windows timeout/Ctrl+C tests clean up an ordinary descendant tree and report unsupported breakaway behavior | RET-001; Windows runner | L | A10 |
| RET-013 / P1 | Planned | Validate Windows executable resolution | Batch preflight and CreateProcess searches may differ; specify executable selection | Native tests cover explicit/implicit .cmd/.bat, PATHEXT, spaces and shadowing; blocked batches never execute implicitly | Windows runner | M | A10 |
| RET-014 / P1 | Planned | Execute and record the platform matrix | Cross-platform claims currently lack results; run existing matrix when remote work is authorized | Windows/Linux/macOS × Python 3.12–3.14 results, skips and failures are recorded without claiming unexecuted passes | Authorized runners / remote work | M | A10 |
| RET-015 / P1 | Planned | Test real junctions and root aliases | Current tests do not create junctions or normal macOS aliases | Native junction/reparse and /tmp-/var-alias cases have explicit accepted/rejected outcomes and useful documentation | RET-014 | M | A10 |
| RET-016 / P2 | Planned | Handle clock rollback explicitly | UTC wall clocks can move while monotonic duration remains valid | Simulated rollback never crashes evidence creation or falsely claims chronological validity; schema documents the chosen policy | RET-009 | S | A06 |
| RET-017 / P1 | Planned | Bound artifact population and work | Discovery has no file-count/total-byte budget; add reviewed limits and early diagnostics | Oversized/deep trees terminate predictably, output stays excluded, duplicates remain deterministic and no source is deleted | RET-006 | M | A04/A07 |
| RET-018 / P2 | Planned | Detect portable artifact path collisions | Case/Unicode differences can make a bundle nonportable | Fixtures for case-fold and normalization collisions produce a documented portable outcome on each filesystem | RET-015 | M | A10 |
| RET-019 / P2 | Planned | Scale stable dependency ordering | Repeated graph scans can dominate large configs; benchmark stable Kahn/priority structures | Stable declaration-order behavior is preserved; large reverse-chain/dense DAG benchmarks improve without weakening cycle errors | None | M | A07 |
| RET-020 / P2 | Planned | Prune repeated glob traversal | Overlapping patterns and recursive states redo work; cache/prune traversals | Exhaustive glob fixtures preserve results and output/link policy; repeated ** patterns stay within measured work bounds | RET-017 | M | A07 |
| RET-021 / P1 | Planned | Unify cancellation state transitions | Cancellation handling differs across checks, collection and publication | Documented lifecycle defines which evidence survives each interruption; repeated signals and partial finalization are tested | RET-001, RET-012 | L | A01/A10 |
| RET-022 / P2 | Planned | Add explicit environment allowlists | Minimal fixed environment breaks legitimate tools; design opt-in per-config allowlists | Only named reviewed keys reach children; values are not dumped into evidence; absent/secret-bearing keys have tested policy | None | M | A11 |
| RET-023 / P1 | Planned | Publish schema compatibility fixtures | Models and prose are the only contract; add machine schema and historical fixtures | JSON schemas/examples validate externally; old valid evidence remains compatible and migrations require explicit versioning | RET-009 | M | A06 |
| RET-024 / P2 | Planned | Centralize built-in check registration | Types/unions/dispatch require coordinated edits; introduce a small explicit registry when justified | One added built-in has a single declared contract, validated config/result types and no CLI/framework dependency | RET-023 | M | Architecture assessment |
| RET-025 / P3 | Planned | Define trusted plugin contracts | No plugins exist; specify versioning, loading and execution trust before implementing | A synthetic opt-in plugin loads under a versioned API; unknown/incompatible plugins fail safely and no sandbox claim is made | RET-024 | L | Architecture assessment |
| RET-026 / P3 | Planned | Design explicit retry policy | Retrying release operations can duplicate effects; add opt-in retry semantics and attempt evidence | Only eligible configured failures retry; all attempts/backoff/cancellation are recorded, with non-idempotent risks documented | RET-021 | L | Workflow assessment |
| RET-027 / P3 | Planned | Add deterministic parallel execution | Sequential execution is limited; introduce bounded scheduler ownership | DAG prerequisites, concurrency caps, cancellation and reproducible result ordering pass stress tests without orphan processes | RET-019, RET-021 | XL | Workflow assessment |
| RET-028 / P3 | Planned | Add safe HTML reporting | Roadmap HTML is absent; implement escaped offline output from existing evidence | Malicious names/logs cannot execute script; rendering reruns no commands and clearly distinguishes integrity from readiness | RET-008, RET-023 | M | A05/roadmap |
| RET-029 / P3 | Planned | Compare evidence across runs | No semantic diff exists; define project/schema/artifact/check comparisons | Comparison identifies added/removed/changed checks/artifacts without claiming authenticity or rerunning checks | RET-023 | M | Product roadmap |
| RET-030 / P3 | Planned | Specify signing and trust policy | Unsigned manifests cannot authenticate origin; design keys, canonical bytes and trust roots first | Written threat model plus verified synthetic signed/invalid/untrusted cases; trust configuration is explicit and versioned | RET-023 | XL | A11 |
| RET-031 / P1 | Planned | Pin reviewed CI inputs | Mutable action tags/resolution make audits drift; pin action SHAs and maintain a separate dev lock | Clean CI can reproduce reviewed versions; updates are explicit; package metadata remains usable as a library | None | S | A08 |
| RET-032 / P1 | Implemented | Add branch coverage reporting | Coverage is unknown; introduce maintained dev-only tooling and targeted gaps | Per-module line/branch results are generated offline; lifecycle/error regressions are covered and thresholds reflect measured risk | RET-004, RET-005 | M | Test quality audit |
| RET-033 / P1 | Verified | Establish dependency advisory checks | No current vulnerability result exists; add reviewed online/offline advisory workflow | Report includes advisory source/date/package matches and explicitly distinguishes unavailable/stale data from a clean result | RET-031 | M | Dependency audit |
| RET-034 / P2 | Planned | Inventory redistribution notices/SBOM | Future bundled binaries may redistribute dependencies; track exact components/licenses | A sample distribution contains appropriate licenses/notices and a reproducible component inventory, including native packages | RET-033 | M | License audit |
| RET-035 / P1 | Planned | Prepare public review documentation | Local evidence links/private disclosure route are incomplete | Clone-only quick start works; local historical evidence is labeled; maintainers select a functioning private disclosure route | Maintainer contact decision | S | A09/A12 |
| RET-036 / P1 | Planned | Verify installed distributions per platform | CI builds packages but mostly tests editable source | Each supported runner installs built wheel in a separate venv, checks import origin and runs synthetic CLI/verify smoke tests | RET-014, RET-031 | M | A10 |

RET-007 remains Planned: the v0.1 changes add a capture budget and bounded renderers, not a fully streaming metadata architecture.
RET-009/A06 and unrelated platform, plugin, HTML, SBOM, signing, server and deployment work remain unimplemented.
RET-021 remains Planned despite the necessary propagation of cancellation from Git inspection; its cross-platform lifecycle scope is broader.
RET-035 still requires a maintainer decision about a private disclosure channel. No contact or issue tracker has been invented.

Publication preparation on 14 December 2026 adds a measured Windows baseline and
the development-only coverage configuration (RET-032 Implemented). Coverage is
91.12% statements and 83.33% branches in the pytest process/threads; subprocesses
are not instrumented. Cross-platform gap analysis and a justified threshold policy
remain open, so this broader task is not marked Verified. RET-033 is Verified only
for the dated 31-package environment and documented online workflow: pip-audit
2.10.1/PyPI found one pip advisory, then no known vulnerabilities or skips after
local pip was updated to 26.2. This does not complete RET-031's CI pinning or certify
other dependency resolutions. See [publication preparation](publication-preparation.md).

## Windows v0.1 compatibility follow-up

All 36 original records above are preserved. Their broad status/acceptance scope is
not replaced by one native environment. Stable WIN identifiers, reproductions, fixes,
regressions and actual platform scope are in [windows-hardening.md](windows-hardening.md).
The previous report's W03 maps to WIN-005, W04 to WIN-003, and W05 to WIN-004.

| Finding | Implemented scope | Remaining broader work |
| --- | --- | --- |
| WIN-001 | Portable glob/device validation; remove the reserved-path deprecation | RET-014 matrix, RET-018 collision policy, RET-020 scaling |
| WIN-002 | Platform-aware metadata consistency with observable mutation/replacement regressions | RET-010 race-resistant handles and RET-011 snapshot policy |
| WIN-003 | Ordinary temporary Git exclusion file, cleanup and native clean/dirty behavior | RET-014/036 wider environments; RET-022 configurable environment policies |
| WIN-004 | Local CLI UTF-8, declared capture codecs and explicit invalid-byte handling | RET-022 general environment allowlists; unlisted encodings require reviewed wrappers |
| WIN-005 | Native strict-mypy platform boundaries | RET-014 full runtime matrix |
| WIN-006 | Prompt Windows wait/drain Ctrl+C within bounded lifecycle | RET-012 Job Objects/process-tree ownership and RET-021 lifecycle redesign remain Planned |
| WIN-007 | Validation-recorder privacy boundary and synthetic runtime diagnostic regressions | RET-035 public review/disclosure process; no comprehensive output redaction claim |

Native Windows junction/sharing tests contribute to RET-015 but do not validate
macOS aliases. A Windows wheel run contributes to RET-036 but does not complete its
per-platform matrix. No v0.2, plugin, retry, parallel, HTML, SBOM, signing or server
work is part of this milestone. Historical Linux verification is not a post-change pass.
