from datetime import UTC, datetime
from pathlib import Path

from ret.config import load_configuration
from ret.domain.models import CheckResult
from ret.execution.workflow import run_workflow


def test_cancelled_check_stops_scheduling_and_records_evidence(project: Path) -> None:
    config, digest = load_configuration(project / "release.yaml")
    config.checks.append(config.checks[0].model_copy(update={"id": "later"}))
    called = []

    def cancel(check, root, version, output):
        called.append(check.id)
        now = datetime.now(UTC)
        return CheckResult(
            id=check.id,
            type=check.type,
            status="cancelled",
            started_at=now,
            finished_at=now,
            duration_seconds=0.0,
            summary="Synthetic interruption.",
        )

    evidence, bundle = run_workflow(config, digest, project, runner=cancel)
    assert called == ["license"]
    assert evidence.status == "cancelled"
    assert [check.status for check in evidence.checks] == ["cancelled", "skipped"]
    assert (bundle / "evidence.json").is_file()
