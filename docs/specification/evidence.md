# Evidence schema 1 and verification contract

The Git snapshot describes only the selected project root. With missing or invalid
local Git metadata, it records Git as unavailable with a null commit. A valid
unborn repository can report dirty status with a null commit.

A run publishes `.ret/evidence/run-<32 lowercase hexadecimal UUID>/` by writing a
temporary sibling and renaming it. Runs never intentionally reuse or overwrite an
existing bundle. Atomic directory rename protects readers on normal local filesystems;
durability across sudden power loss and hostile concurrent directory races is not guaranteed.

```
run-<uuid>/
  evidence.json
  artifacts.json
  SHA256SUMS
  report.md
```

JSON is UTF-8, sorted by key, indented two spaces with a final LF. Artifact records
are sorted by relative POSIX path and unique. Documents larger than 32 MiB cannot
be published/read. No artifacts are silently copied. To transport evidence, transport
the artifact tree separately and provide its root explicitly to `ret verify`.

JSON C0 controls are escaped, and hardening also escapes DEL/C1 as Unicode escape
sequences. Normal Unicode remains readable. Parsed values, including explicitly
captured command output, are preserved. Schema 1 fields and accepted old bundles
remain compatible; a newly generated report may have different escape bytes from
an older stored JSON document without changing its parsed meaning.

`evidence.json` contains schema_version (1), ret_version, run_id, project (name,
version), UTC started_at/finished_at, monotonic duration_seconds, status, checks,
artifacts, git, configuration_sha256 and errors. The configuration digest hashes
the exact UTF-8 source bytes, including comments; the original config is not copied.
Keep the reviewed configuration separately to relate its digest to executed check IDs.
Git state is a snapshot from before checks run, not a claim about the final tree.

Each check records id, type, status, timestamps, duration, nullable exit_code, summary,
nullable structured error (code/message), nullable stdout/stderr and output_truncated.
Checks appear in actual execution order, including skipped results. All checks are
required. Failed/timed_out/skipped outcomes yield failed readiness; operational errors
yield error; cancellation yields cancelled. Remaining checks skip after cancellation.
Missing collection artifacts produce error readiness while preserving check results.

Per-stream limits and a shared 2 MiB run retention budget apply to captured bytes.
output_truncated is true when retention or forced drain stopping omits output; summary
provides a human explanation. This uses existing fields; no schema migration is needed.
Capture exhaustion alone does not fail a check. Up to 12 MiB of JSON string content
can represent the retained bytes, leaving space for ordinary metadata under the
32 MiB document cap. Very large noncapture metadata can still prevent publication.
Expected cleanup failures are recorded in structured error information and the summary;
the original failed/timed_out/cancelled outcome is retained. A previously passed command
with failed cleanup becomes an operational error. Terminal controls are visibly encoded
in Markdown fields; generated line layout is preserved, and raw capture is not embedded
in Markdown reports. Sanitization does not redact sensitive values.

Each artifact has `path`, integer byte `size`, and lowercase hexadecimal `sha256`.
`artifacts.json` is `{schema_version: 1, artifacts: [...]}` and must agree exactly with
evidence.json. SHA256SUMS contains `<64 lowercase hex><two spaces><relative path><LF>`
for every sorted artifact. Paths cannot contain backslashes or line breaks, so GNU
checksum escaping is unnecessary. With no artifacts this file is empty.

Verification is read-only and never executes commands, reruns checks or invokes Git.
It rejects malformed/duplicate-key JSON, unsupported versions, unknown fields,
invalid paths, duplicate/unsorted artifacts, inconsistent readiness, missing required
manifest files and discrepancies between the manifests/checksum file. It streams
current artifact hashes from the explicit root and compares both size and digest.
It does not compare the retained configuration or authenticate metadata. It ignores
extra bundle files and does not validate report.md, which can be regenerated.

Verification success means consistency of recorded integrity, even if the recorded
release readiness is failed/error/cancelled. The CLI prints both facts separately.
No digital signatures or trust roots are implemented. An empty artifact list verifies
zero files; that is not proof that a release produced distributable artifacts.

## Observable artifact stability

SHA-256 reads at most 1 MiB per iteration. Before opening, while open, after reading,
and after closing, RET compares file identity (device/inode where the filesystem
supplies them), size and nanosecond modification time. The streamed byte count must
also match the original size. POSIX ctime participates across all observations.
On Windows, path stat may expose creation time as deprecated ctime while descriptor
fstat exposes change time. RET checks path ctime before/after and handle ctime
before/after separately, rather than comparing unlike timestamps across accessors.
Both kinds of observable changes still cause failure. The original source is never
modified by hashing or verification.

Observable replacement, same-size writes with changed metadata, missing files and
read failures are rejected. Windows sharing can block a rename/replacement while
the file is open; this OS denial is distinct from RET detecting a completed swap.
Filesystem precision, missing identity data, restored metadata, changes between
observations and changes after hashing limit detection. No race-free snapshot,
exclusive access or complete TOCTOU defense is claimed. Stop writers and reverify.
