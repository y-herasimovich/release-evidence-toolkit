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
An interrupt recorded while starting a command takes priority if the launch fails.
RET records the check as cancelled, skips all later checks, and exits 130. A launch
failure without cancellation remains an operational error.
Cancellation before checks or during publication can return 130 without a completed
bundle. Temporary publication is removed where filesystem access permits; finalization
is by rename, so no partly written final directory is exposed. Windows descendant
termination remains outside the cleanup guarantee. No remote/network operation
is introduced by these commands; explicitly configured trusted commands can use the host.

Native Windows dedicated-console tests now exercise Ctrl+C during waiting and
draining. Windows waits return to Python at intervals of at most 0.1 seconds with
one monotonic command timeout budget. This improves signal responsiveness, not
process-tree ownership or a hard real-time cancellation bound. Exit 130 and cancelled
evidence remain the contract; Windows descendants can survive, including a Python
payload launched through a venv launcher. RET does not signal processes by name or
add Job Objects.

RET configures its process-local stdout/stderr text wrappers before top-level
command/option parsing for UTF-8, including
redirected JSON/Markdown. Evidence and `report --output` files remain UTF-8 with LF.
This changes no global Windows code page or caller environment. Consumers of redirected
CLI output should decode UTF-8 explicitly, even when their own default encoding is
legacy. Python/non-Python command output follows the separate configuration policy.
