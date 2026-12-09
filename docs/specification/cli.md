# CLI contract for v0.1 hardening

| Exit | Category | Examples |
| --- | --- | --- |
| 0 | Success | Valid configuration, passed run, consistent integrity, generated report |
| 1 | Release failure | Check failed, timed out, or skipped after a prerequisite failed |
| 2 | Invalid configuration or usage | Malformed/tagged scalar YAML, unsupported schema, bad CLI arguments |
| 3 | Operational error | Missing executable, inaccessible run root, collection/write/renderer failure |
| 4 | Verification input/integrity failure | Invalid/missing bundle or root, inaccessible/missing/changed artifact, malformed manifest |
| 130 | Cancellation | Ctrl+C during owned command lifecycle or before final publication |

Expected supported input failures have sanitized diagnostics and no traceback. Safe
relative artifact/check information may appear, but raw absolute OS error strings and
configuration scalar values are not dumped. Unexpected implementation defects are
not blanket-caught as input errors. Human-facing untrusted fields encode terminal
controls; normal output layout is generated separately.

ret init creates only a new config. ret validate parses/models/orders without running
commands. ret run executes trusted commands and publishes a new bundle when possible.
ret verify reads schema/manifests and explicit-root artifacts without executing content
or modifying the bundle. Exit 0 means integrity consistency, even for failed readiness.
ret report reads existing evidence without checking current files or running commands;
--output creates a new file, never overwriting an existing one.

Cancellation during a check can publish cancelled evidence and skip remaining checks.
Cancellation before checks or during publication can return 130 without a completed
bundle. Temporary publication is removed where filesystem access permits; finalization
is by rename, so no partly written final directory is exposed. Windows descendant
termination and native console semantics remain unverified. No remote/network operation
is introduced by these commands; explicitly configured trusted commands can use the host.
