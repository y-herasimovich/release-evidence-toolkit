# Security and privacy boundaries

Configuration is trusted executable input. Commands receive argv with `shell=False`,
stdin disconnected and cwd set to the project root. RET does not evaluate Python
configuration or shell expressions. An explicitly configured shell interpreter can
still execute shell code; that is the user's trusted command. Windows `.bat` and
`.cmd` executables are unsupported, including implicit PATH resolution to these files.
This is not a sandbox: trusted commands can access the host, network and all user files.

Child processes inherit only PATH, SYSTEMROOT, WINDIR, COMSPEC, PATHEXT, TMP, TEMP,
TMPDIR, LANG and LC_ALL when present. No arbitrary environment variables, Python
startup injection settings, home-directory variables or Git override variables are
forwarded. Commands requiring extra environment settings currently need a reviewed
wrapper. This may limit credential-based tools and user configuration discovery.
The host environment itself is never dumped or serialized.

Output is discarded by default. `capture_output: true` retains up to max_output_bytes
**per stream** (64 KiB default, 1 MiB maximum) while continuing to drain both streams.
Each workflow additionally retains at most 2 MiB of raw command bytes across stdout,
stderr and all checks. Even after this budget is exhausted, both pipes are drained
and actual outcomes retained. output_truncated and summaries disclose omitted output.
Escaping can expand this captured JSON string content to at most 12 MiB; document
renderers stop at 32 MiB. These limits do not claim a universal process-memory bound:
models, metadata, traversal and temporary strings also consume memory. Artifact-count
limits and fully streaming metadata remain planned work. Byte-limited UTF-8 output
may end with a replacement character. Allocation between simultaneous streams can vary.
UTF-8 decode replaces invalid bytes. Captured output is stored in evidence.json and
can contain secrets, absolute paths and personal data. RET does not promise redaction.
The supplied example emits only synthetic output. Review evidence before sharing.
Generic diagnostics avoid raw OS exception text, executable names and argv values.

On POSIX, normal exit, timeout, Ctrl+C and exceptional exits clean up the process
group RET created and reap its direct child. This includes a parent that exits while
an ordinary descendant retains a pipe. SIGINT is deferred during handle acquisition
and bounded cleanup; repeated requests preserve cancellation. Workers use nonblocking
pipe reads, a shared retention budget, a stop event and bounded joins. Cleanup allows
2 seconds to reap, then bounded 0.5-second worker joins; these are wait budgets, not
a hard real-time guarantee under arbitrary OS failure. Expected cleanup failures are
recorded without replacing an original failed/timed-out/cancelled result; a previously
passed result becomes error if cleanup fails. An unclosed escaped pipe is diagnosed.
Descendants that create a new session can escape. On Windows only the direct child
is killed; descendants may survive. Native Windows/macOS execution has not been
verified here. RET does not terminate processes by name. SIGTERM/power loss is not a
graceful cancellation protocol. Interrupted collection/finalization may not leave a
complete bundle; incomplete temporary directories are not valid evidence.

Paths must be valid Unicode, relative POSIX-style paths. Traversal, drive/UNC paths, C0/DEL
characters, Windows reserved device names, reserved characters, trailing dots/spaces,
symlinks (including dangling ones) and junctions are rejected. The root must be a
real directory, with no linked ancestors. Artifacts must be regular files; filenames
with unsupported portable characters cause collection failure. Globs are case sensitive.
Output is excluded during discovery; unmatched declared patterns are errors.

Filesystem checks reduce accidental escapes but do not defend against an adversary
mutating directories between checks and open/rename. Hard links, mount points and
privileged hostile filesystem changes are outside the isolation boundary. Streaming
hashes compare file identity, size, mtime and ctime before/open/after reads. Detected
changes fail collection; undetectable races or modification after hashing are possible.
Stop artifact writers and rerun verification before release. RET never deletes source artifacts.

Git metadata records only availability, HEAD commit and dirty status at run start.
The git-clean check reads state at its own execution time. Only explicit worktree
roots with .git are inspected; ancestors are not searched. Git config is not collected.
Normal Git ignore rules apply; output.directory is excluded. No filenames from Git
status, remotes or personal Git settings are stored. No Git commands run during verification.

Expected path inspection/resolution/stat/open/traversal failures become sanitized
domain errors, preserving safe relative artifact information rather than raw OS
exception strings. Invalid configuration/loading returns 2, execution/output errors 3,
and invalid bundle/root/artifact verification inputs 4. Inaccessible inputs are not
accepted as valid. Reporting and verification never alter existing bundles or execute
their content. Unexpected programming defects are not universally swallowed.

Human presentation fields visibly encode C0, DEL and C1 as ASCII escapes before
Markdown escaping. This neutralizes ESC/ANSI/OSC instructions and C1 equivalents.
Normal Unicode is preserved; renderers add their own line layout. JSON escapes C0,
DEL and C1 without altering parsed values. Stored explicitly retained output still
contains its original decoded values after JSON parsing and can contain secrets.
Terminal safety is not redaction or a complete Unicode spoofing defense.

Evidence is unsigned. An attacker can replace evidence, manifests and files together.
SHA-256 detects changes relative to the supplied record, not authenticity. report.md
is a convenience view, not a separately authenticated file. No network, telemetry,
accounts, machine IDs or user identifiers are intentionally generated by RET.
