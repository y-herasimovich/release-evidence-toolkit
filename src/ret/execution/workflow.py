"""Validated sequential workflow; failures are evidence rather than exceptions."""

import time
import uuid
from datetime import UTC, datetime
from functools import partial
from pathlib import Path

from ret import __version__
from ret.checks import CheckRunner, run_check
from ret.config import Configuration
from ret.domain.graph import execution_order
from ret.domain.models import Artifact, CheckResult, ErrorInfo, Evidence, readiness
from ret.domain.paths import contained, project_root
from ret.errors import OperationError
from ret.evidence.artifacts import discover, hash_artifact
from ret.evidence.bundle import publish
from ret.execution.capture import CaptureBudget
from ret.git import inspect_git


def run_workflow(
    config: Configuration, digest: str, root: Path, runner: CheckRunner | None = None
) -> tuple[Evidence, Path]:
    root = project_root(root)
    output = contained(root, config.output.directory)
    started = datetime.now(UTC)
    clock = time.monotonic()
    # Snapshot Git before RET creates any output or configured commands mutate the tree.
    git = inspect_git(root, config.output.directory)
    by_id = {check.id: check for check in config.checks}
    results: dict[str, CheckResult] = {}
    cancelled = False
    execute: CheckRunner = (
        runner if runner is not None else partial(run_check, budget=CaptureBudget())
    )
    for identifier in execution_order({check.id: check.depends_on for check in config.checks}):
        check = by_id[identifier]
        if cancelled or any(
            results[dependency].status != "passed" for dependency in check.depends_on
        ):
            now = datetime.now(UTC)
            result = CheckResult(
                id=check.id,
                type=check.type,
                status="skipped",
                started_at=now,
                finished_at=now,
                duration_seconds=0.0,
                summary="Run cancelled." if cancelled else "Prerequisite did not pass.",
            )
        else:
            result = execute(check, root, config.project.version, config.output.directory)
        results[identifier] = result
        cancelled |= result.status == "cancelled"
    errors: list[ErrorInfo] = []
    artifacts: list[Artifact] = []
    if not cancelled:
        try:
            paths = discover(root, config.artifacts, output)
            artifacts = [hash_artifact(root, path.relative_to(root).as_posix()) for path in paths]
        except OperationError as exc:
            errors.append(
                ErrorInfo(
                    code="artifact_collection_error",
                    message=str(exc),
                )
            )
        except KeyboardInterrupt:
            errors.append(
                ErrorInfo(
                    code="cancelled",
                    message="Artifact collection interrupted.",
                )
            )
    checks = list(results.values())
    evidence = Evidence(
        schema_version=1,
        ret_version=__version__,
        run_id=uuid.uuid4().hex,
        project=config.project,
        started_at=started,
        finished_at=datetime.now(UTC),
        duration_seconds=time.monotonic() - clock,
        status=readiness(checks, errors),
        checks=checks,
        artifacts=artifacts,
        git=git,
        configuration_sha256=digest,
        errors=errors,
    )
    return evidence, publish(evidence, output)
