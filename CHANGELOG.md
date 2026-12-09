# Changelog

## Unreleased — v0.1.0 hardening

- Clean the owned process lifecycle through POSIX cancellation and output draining;
  defer repeated SIGINT during bounded cleanup and preserve cleanup diagnostics.
- Normalize known YAML scalar-constructor and filesystem input errors into the
  documented CLI categories, with sanitized diagnostics.
- Cap retained command output at 2 MiB across each run; preserve check outcomes and
  explicitly flag truncation while continuing to drain both streams.
- Visibly encode terminal controls in human fields and escape C1/DEL in JSON without
  changing parsed data. Evidence schema remains 1.
- Add real-signal lifecycle tests, the exit-code matrix, original audit reproductions,
  a preserved 36-task backlog and offline transfer instructions. Linux verification
  is recorded separately; Windows/macOS process-tree behavior remains unverified.

## 0.1.0 — foundation

- Strict schema-1 YAML validation and stable sequential dependency execution.
- Six built-in checks, bounded opt-in process capture, timeouts and Ctrl+C handling.
- Referenced artifact discovery, streamed SHA-256, unique evidence bundles, JSON and Markdown.
- Read-only evidence verification and stable CLI exit codes.
- Synthetic tests/example and Windows, Linux, macOS CI configuration.

This is the initial local development milestone. It has not been published to a
package registry, and remote CI has not been executed during development.
