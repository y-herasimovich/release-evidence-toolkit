# Development platforms

Initial development ran on Linux with Python 3.12.14 and Git 2.56.1, in the approved
`/workspace/RET` directory. The requested `S:\Projects\RET` Windows directory was not
mounted during that historical session. Python's minimum remains 3.12.

CI is configured for Windows/Linux/macOS and Python 3.12–3.14. A workflow file is not
evidence of a remote pass. No remote repository, remote CI run or publishing exists
in the historical foundation milestone. Windows symlink creation may require developer mode/privileges;
tests report such skips. Process-tree termination remains a documented limitation.

No global packages or system settings were changed. Runtime/dev dependencies are in
`.venv`, and download caches are ignored under `.ret/pip-cache`. Source is portable;
use `.venv\Scripts\python.exe` on Windows and `.venv/bin/python` on POSIX. Activation
is optional if invoking those executables directly.

The focused Windows v0.1 compatibility milestone uses native Windows 10 x64 build
19045, Python 3.13.14 and Git 2.56.0.windows.2 in `S:\Projects\RET`. The existing
`.venv` is reused. See [the compatibility register](windows-hardening.md) and its
named ignored evidence directory for actual native results and limitations. The
initial failed Windows results and the historical Linux hardening report remain
unchanged. No Linux/macOS runtime regression pass after these source changes is
claimed. Static mypy targets are not substitutes for OS execution.

Native tests retain explicit POSIX signal/group/FIFO skips on Windows. Windows
console/junction/sharing tests have corresponding technical Windows-only reasons on
other platforms. Link-creation privilege failures remain explicit environmental
limitations. Python tempfile sandbox-token denials are recorded separately and
handled through native approvals, without changing security policy or adding skips.

CLI output and evidence are UTF-8. Parent test fixtures decode them explicitly;
legacy/default and explicit-UTF-8 subprocess tests remain distinct. RET's local
stream policy does not set global PYTHONUTF8 or alter Windows console code pages.

The 14 December 2026 publication-preparation run collected the same 251 tests:
236 passed, 15 skipped, no failures/errors/warnings. Thirteen skips are POSIX-only;
two existing symlink cases skipped because the current Windows token cannot create
symlinks. Earlier 238-pass/13-skip results remain valid historical evidence for their
recorded token/environment. No Windows feature or security setting was changed.
WSL distribution enumeration failed in the current environment; no usable Linux
runner or post-change Linux/macOS runtime result was established. See
[publication preparation](publication-preparation.md) for measurement scope.
