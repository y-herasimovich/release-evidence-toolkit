# Configuration schema 1

UTF-8 YAML, at most 1 MiB. Unknown fields, duplicate keys, aliases, anchors and
unsupported schema versions are errors. Validation never runs commands. Paths use
forward slashes relative to the selected project root; absolute paths, traversal,
links and junctions are unsupported. No interpolation or shell expansion occurs.

Required: `schema_version: 1`, `project: {name: ..., version: "..."}`, and a nonempty
`checks` list. All checks have a unique `id` (ASCII alphanumeric, dash, underscore;
1–80 characters) and optional unique `depends_on` identifiers. Missing references
and cycles fail validation. Ready checks run in declaration order, sequentially.

| Type | Additional fields | Meaning |
| --- | --- | --- |
| command | command: nonempty string list; timeout_seconds: integer 1–86400 (120); capture_output: boolean (false); max_output_bytes: integer 1–1048576 (65536) | Launch without a shell in the project root |
| required-file | path | Must be a regular file |
| forbidden-file | path | Must not exist (directories also fail) |
| version-match | path | UTF-8 file, at most 64 KiB; stripped content equals project.version exactly |
| artifact-exists | pattern | At least one regular file matches |
| git-clean | none | Selected root must be a Git worktree root; tracked and untracked changes fail |

`artifacts` is an optional list of relative glob patterns. `*`, `?`, character
classes and full-segment `**` are supported, case sensitive on all platforms.
Each declared pattern must match at least one file. Duplicate matches are deduplicated.
`output.directory` defaults to `.ret/evidence` and is always excluded from discovery.
Quote versions and other strings that YAML would otherwise parse as numbers.

The default root is the configuration's parent. `--root` selects another root and
the configuration must be inside it. All checks are required; any failed prerequisite
skips its dependent checks. There are no optional checks, retries or parallel runs.
Schema changes require an explicit new version; no implicit migrations are performed.

Hardening does not add configuration fields or change schema_version. Numeric and
timestamp/boolean constructor failures become sanitized configuration errors (exit 2),
including explicitly tagged malformed scalars and integers above Python's conversion
limit. Loading and validation never start commands.

capture_output remains opt-in, with max_output_bytes per stream. All command checks
also share a fixed 2 MiB raw-byte retention budget per workflow, including stdout and
stderr together. When either limit is reached, excess bytes are drained/discarded;
checks keep running and preserve their actual status/exit code. output_truncated and
the result summary disclose truncation. Allocation between concurrent stdout/stderr
drainers is not deterministic. A byte boundary can split UTF-8; replacement decoding
is still used. There is no implicit environment interpolation or secret redaction.
