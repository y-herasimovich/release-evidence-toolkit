# Changelog

## Unreleased — v0.1.0 external review corrections

- Bind Git snapshots and `git-clean` to the selected worktree so invalid local
  metadata cannot record an ancestor's commit.
- Honor Ctrl+C received during command startup even when the launch fails.
- Report malformed tagged numbers and out-of-range YAML Unicode escapes as
  configuration errors. Clarify the existing check-ID grammar.
- Document the external review findings and use explicit refs for external bundles.

## Unreleased — Windows v0.1.0 compatibility

- Add development-only statement/branch coverage configuration and dated publication
  preparation, advisory-audit and evidence-isolation guidance.
- Accept portable artifact globs without deprecated Windows reserved-path checks;
  keep literal paths, reserved devices, links and traversal protections strict.
- Compare Windows artifact metadata within the appropriate stat accessor while
  retaining streamed hashes and observable mutation/replacement detection.
- Use a temporary regular Git exclusion file instead of NUL, without modifying
  user configuration or Git ownership protections.
- Emit CLI UTF-8 locally; support explicit captured-output codecs and disclose
  visible invalid-byte escapes. Keep schema-1 evidence and existing configurations.
- Make strict mypy platform boundaries explicit and improve Windows Ctrl+C latency
  with short waits. Direct-child-only termination remains a Windows limitation.
- Add native regressions and explicit UTF-8 fixture I/O. Historical Linux results
  are preserved; post-change Linux/macOS runtime verification is not claimed.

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
