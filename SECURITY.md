# Security policy

RET v0.1.0 is a development foundation, without a production support guarantee.
Read [the security model](docs/security/model.md) before executing configuration.

Configuration commands run with the current user's permissions. Only run configurations
you have reviewed and trust. RET is not a security sandbox. Evidence is unsigned.

Command output retention is bounded per stream and per run, but retained output may
still contain secrets. Human presentation encodes terminal control characters;
machine JSON retains their values using escapes. Neither mechanism is redaction.
POSIX cleanup targets the group RET created; detached sessions are not contained.
Windows process-tree termination is not implemented. See the security model for
the tested lifecycle, filesystem error policy and resource boundaries.

## Reporting a vulnerability

Sign in to GitHub and submit a private report through
[GitHub Private Vulnerability Reporting](https://github.com/y-herasimovich/release-evidence-toolkit/security/advisories/new).

Do not post sensitive vulnerability details in public issues, including exploit
details that could expose a live system. Reproduce with synthetic inputs and
omit live credentials, private paths, raw sensitive output, and customer files.

RET runs locally without telemetry.
