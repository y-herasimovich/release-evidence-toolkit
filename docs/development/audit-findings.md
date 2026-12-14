# Historical audit findings and subsequent resolution

Audit: 9 December 2026, original revision 815c8f503c4f1172765e63cd399ddfad5e42f844.
The audit verdict at that revision was NOT READY. The original complete report was
read during hardening and remains unchanged in the session's audit artifacts. This
tracked register preserves every finding without rewriting the historical verdict.
The separate hardening-report.md records new behavior and actual verification.

| Finding | Original severity and observation | Hardening scope / current resolution |
| --- | --- | --- |
| A01 | HIGH: SIGINT during output draining returned 130 with an ordinary POSIX descendant alive | RET-001/004: ownership through finally, bounded nonblocking drain shutdown, deferred repeated SIGINT, cleanup diagnostics and real-signal tests; see verification report |
| A02 | MEDIUM: malformed tagged integers/oversized integer conversions produced traceback and exit 1 | RET-002/005: normalize only known scalar-constructor failures, with sanitized diagnostics; validate/run return 2 |
| A03 | MEDIUM: an overlong verification root leaked raw OSError/absolute path and returned 1 | RET-003/005: shared expected-filesystem-error boundaries; verification input failures return 4 |
| A04 | MEDIUM: 6 MiB of NUL output expanded to about 36 MiB JSON, returning 3 with no bundle; observed child peak RSS 109,192 KiB in the audit probe | RET-006: fixed 2 MiB run retention budget, continuing drainage and preserved outcomes; bounded document rendering; no universal heap-memory guarantee or fully streaming metadata claim |
| A05 | MEDIUM: ESC/C1/OSC-capable presentation fields could emit terminal controls | RET-008: visible human-field escapes and faithful JSON control escaping; no secret-redaction claim |
| A06 | LOW: impossible check/run chronology was accepted; Git-state invariants incomplete | Planned, RET-009/016/023; deliberately not changed in this scope |
| A07 | LOW: repeated dependency scans/glob states can scale poorly | Planned, RET-017/019/020; no new scheduler/discovery architecture |
| A08 | LOW: mutable CI action tags and unpinned development resolution | Planned, RET-031/033; no unrelated dependency/CI changes |
| A09 | LOW: no concrete private disclosure channel for external reviewers | Planned, RET-035; contact decision remains with the maintainer |
| A10 | INFORMATIONAL: Windows/macOS and Python 3.13/3.14 not executed; native process/path behavior unverified | Planned platform tasks RET-012–015/036; Linux-only verification remains explicit |
| A11 | INFORMATIONAL: unsigned integrity is not authenticity; hostile path swaps, hard links and mounts are outside the filesystem guarantee | Known boundary; RET-010/011/030 remain planned; no sandbox/signing claims |
| A12 | INFORMATIONAL: historical development report references local ignored evidence and approved project paths | Historical record retained; offline-transfer.md explains what a clone/bundle actually contains; broader public-review work remains planned |

The complete original 36-item task list is preserved in backlog.md. Only RET-001–006
and RET-008 are selected for this session. A fixed finding is not erased, and a
passing regression is not evidence that unrelated roadmap work has been implemented.

The subsequent native Windows validation and focused v0.1 compatibility milestone
are recorded separately in [windows-hardening.md](windows-hardening.md), using
WIN-001 through WIN-007. The original A01–A12 observations and verdict above are
historical and remain intact. Native Windows results do not retroactively establish
post-change Linux/macOS verification or complete the broader 36-task roadmap.
