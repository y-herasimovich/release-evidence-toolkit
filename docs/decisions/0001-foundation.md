# ADR 0001: Local-first, typed sequential release evidence

Status: accepted for v0.1.0.

Context: maintainers need portable evidence without a hosted service, and checks
must remain testable independently of the CLI. Arbitrary build systems already
exist; RET should orchestrate explicit evidence checks rather than replace them.

Decision: use Python 3.12+, Typer only at the CLI boundary, strict Pydantic models,
safe versioned YAML and a stable sequential dependency graph. Prefer standard-library
processes, filesystem traversal, JSON and SHA-256. Keep dependencies small and
publish a closed evidence schema. Use explicit project roots for referenced artifacts.

Trade-offs: Python must be installed; concurrency and plugins are deferred. Referenced
artifacts avoid hidden large copies, but users must transport them separately. Hashes
detect inconsistencies without authenticating an author. Configurations execute with
the user's permissions and must be trusted. Signing requires a later trust model.

Alternatives: a hosted service would add identity, storage and privacy obligations;
a shell-script implementation would weaken typing and portability; implicit copying
would create storage surprises; parallel execution would complicate cancellation and
ordering before the sequential contract is established.
