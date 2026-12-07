# RET development instructions

Read this file before changing this repository. RET is an independent, local-first
open-source release evidence tool. Keep all project work inside this repository;
ordinary toolchain operations are the only exception. Never inspect unrelated
repositories, browser profiles, credential stores, SSH keys, private files, or shell history.

Use only synthetic examples and fixtures. Never capture environment dumps, machine
identifiers, credentials, personal data, or unrelated Git configuration. The supplied
Git author identity belongs only in repository-local Git configuration.

Keep business logic independent of Typer. Use typed Python 3.12+, pathlib, explicit
dependencies, Pydantic validation, safe YAML, shell=False, bounded opt-in command
capture, streamed hashes, and versioned deterministic serialization. Reject traversal,
symlinks and junctions. Preserve source artifacts and prior evidence bundles.
Configuration is trusted executable input; RET is not a sandbox. Hashes do not prove
authenticity. Report actual behavior and known platform limitations.

For every behavior change add meaningful tests and update specifications and user
documentation. Run pytest, Ruff format/check, mypy, build, and relevant CLI smoke
checks before claiming completion. No placeholders, fabricated results or history.

Preserve existing work and the existing repository-local Git author identity.
Leave global Git settings unchanged. Obtain explicit authorization before
creating remotes, pushing, uploading repository contents, publishing packages,
or enabling telemetry. Keep private evidence, reports and backups out of
publication and external review.

Done means executable behavior, tested failures, passing configured checks, accurate
documentation, no unrelated modifications, and disclosed limitations. New features
must have real responsibilities; defer unsupported behavior to ROADMAP.md.
