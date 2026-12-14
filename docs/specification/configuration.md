# Configuration schema 1

UTF-8 YAML, at most 1 MiB. Unknown fields, duplicate keys, aliases, anchors and
unsupported schema versions are errors. Validation never runs commands. Paths use
forward slashes relative to the selected project root; absolute paths, traversal,
links and junctions are unsupported. No interpolation or shell expansion occurs.

Required: `schema_version: 1`, `project: {name: ..., version: "..."}`, and a nonempty
`checks` list. Each check has a unique `id` starting with an ASCII alphanumeric
character, followed by up to 79 ASCII alphanumeric characters, dashes or
underscores. Optional `depends_on` identifiers must be unique. Missing references
and cycles fail validation. Ready checks run in declaration order, sequentially.

| Type | Additional fields | Meaning |
| --- | --- | --- |
| command | command: nonempty string list; timeout_seconds: integer 1–86400 (120); capture_output: boolean (false); max_output_bytes: integer 1–1048576 (65536); output_encoding: supported text codec (utf-8) | Launch without a shell in the project root |
| required-file | path | Must be a regular file |
| forbidden-file | path | Must not exist (directories also fail) |
| version-match | path | UTF-8 file, at most 64 KiB; stripped content equals project.version exactly |
| artifact-exists | pattern | At least one regular file matches |
| git-clean | none | Selected root must have valid local Git worktree metadata. Missing or invalid metadata returns an operational error. Tracked and untracked changes fail the check |

`artifacts` is an optional list of relative glob patterns. `*`, `?`, character
classes and full-segment `**` are supported, case sensitive on all platforms.
Each declared pattern must match at least one file. Duplicate matches are deduplicated.
`output.directory` defaults to `.ret/evidence` and is always excluded from discovery.
Glob operators are validated separately from literal path characters. Literal
components naming Windows devices (including COM/LPT superscript digits and
CONIN$/CONOUT$) remain rejected, including device stems with extensions. A glob
that could match a device name does not authorize that name as a literal artifact
path. Literal check/output paths never gain glob operators.
Quote versions and other strings that YAML would otherwise parse as numbers.

The default root is the configuration's parent. `--root` selects another root and
the configuration must be inside it. All checks are required; any failed prerequisite
skips its dependent checks. There are no optional checks, retries or parallel runs.
Changes that invalidate existing configurations require an explicit new schema
version; no implicit migrations are performed. The optional `output_encoding`
extension below retains schema 1 and accepts existing schema-1 configurations.
Earlier RET versions reject this new field as unknown; compatibility with existing
input does not imply that older readers accept newly added fields.

The earlier hardening did not add configuration fields or change schema_version. Numeric and
timestamp/boolean constructor failures become sanitized configuration errors (exit 2),
including explicitly tagged malformed scalars and integers above Python's conversion
limit. Empty tagged numbers, tagged floats containing only underscores and quoted
Unicode escapes outside the Unicode range also return a configuration error. Loading
and validation never start commands.

Git inspection binds its commands to the selected root and its local metadata. A
valid linked worktree is supported. A valid unborn repository can report clean or
dirty with a null commit. Missing or unusable metadata never triggers an ancestor
search. The automatic snapshot records Git as unavailable and an explicit
`git-clean` check reports an operational error.
Git inspection also reports unavailable if the parent path contains Git's
ceiling-list separator (`;` on Windows, `:` on POSIX).

capture_output remains opt-in, with max_output_bytes per stream. All command checks
also share a fixed 2 MiB raw-byte retention budget per workflow, including stdout and
stderr together. When either limit is reached, excess bytes are drained/discarded;
checks keep running and preserve their actual status/exit code. output_truncated and
the result summary disclose truncation. Allocation between concurrent stdout/stderr
drainers is not deterministic. A byte boundary can split a multibyte character;
undecodable bytes are visibly escaped and disclosed in the result summary. There
is no implicit environment interpolation or secret redaction.

## Explicit output encoding (Windows compatibility hardening)

The optional command field `output_encoding` defaults to `utf-8`. Supported values:
`utf-8`, `utf-16`, `utf-16-le`, `utf-16-be`, `utf-32`, `utf-32-le`, `utf-32-be`,
`ascii`, `latin-1`, `cp1250`, `cp1251`, `cp1252`, `cp437`, `cp850`, `cp852`, `cp866`.
Unknown or transformation codecs fail configuration validation. Choose the actual
encoding produced by a non-Python tool; RET performs no encoding detection and does
not change global console code pages. Explicit little/big endian codecs are useful
for tools without a byte-order marker.

RET generates `PYTHONIOENCODING=<output_encoding>:strict` for each child, rather than
inheriting a Python startup setting. This defines Python child stdout/stderr encoding;
it does not control every other executable. Programs that override their own Python
stdio policy still need a matching declaration or reviewed wrapper. Retained bytes
are first decoded strictly; invalid sequences use `backslashreplace` byte escapes,
and the summary says decoding used escapes. Such text is diagnostic, not a byte-perfect
binary archive; a literal backslash escape and an escaped invalid byte can look alike.
Capture budgets count raw bytes before decoding; encoding errors do not hide truncation
or change the command's actual exit status. Existing schema-1 configurations remain
valid. Evidence schema remains 1; the reviewed configuration digest and summary
relate results to this optional configuration field.
