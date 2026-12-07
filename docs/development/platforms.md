# Development platforms

Initial development ran on Linux with Python 3.12.14 and Git 2.56.1, in the approved
`/workspace/RET` directory. The requested `S:\Projects\RET` Windows directory was not
mounted; Windows behavior has not been locally verified. Python's minimum remains 3.12.

CI is configured for Windows/Linux/macOS and Python 3.12–3.14. A workflow file is not
evidence of a remote pass. No remote repository, remote CI run or publishing exists
in this milestone. Windows symlink creation may require developer mode/privileges;
tests report such skips. Process-tree termination remains a documented limitation.

No global packages or system settings were changed. Runtime/dev dependencies are in
`.venv`, and download caches are ignored under `.ret/pip-cache`. Source is portable;
use `.venv\Scripts\python.exe` on Windows and `.venv/bin/python` on POSIX. Activation
is optional if invoking those executables directly.
