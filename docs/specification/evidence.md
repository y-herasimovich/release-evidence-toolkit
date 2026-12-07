# Evidence schema 1 and verification contract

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
