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

Do not post live credentials, private paths, raw sensitive output or customer files
in issues. Reproduce with synthetic inputs. A private disclosure contact is not yet
established; until one is announced, withhold exploit details that would expose a live
system. No external reporting endpoint or telemetry is configured by this project.
