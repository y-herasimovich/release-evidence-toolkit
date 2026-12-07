"""Versioned evidence records with strict invariants and portable paths."""

from datetime import datetime
from typing import Literal, Self

from pydantic import Field, StrictInt, field_validator, model_validator

from ret.domain.base import Model, Project
from ret.domain.paths import portable_path

Status = Literal["passed", "failed", "skipped", "error", "timed_out", "cancelled"]
RunStatus = Literal["passed", "failed", "error", "cancelled"]
CheckType = Literal[
    "command", "required-file", "forbidden-file", "version-match", "artifact-exists", "git-clean"
]


class ErrorInfo(Model):
    code: str
    message: str


class TimedRecord(Model):
    started_at: datetime
    finished_at: datetime
    duration_seconds: float = Field(ge=0, allow_inf_nan=False)

    @field_validator("started_at", "finished_at")
    @classmethod
    def aware_utc(cls, value: datetime) -> datetime:
        offset = value.utcoffset()
        if offset is None or offset.total_seconds() != 0:
            raise ValueError("Timestamps must be timezone-aware UTC.")
        return value

    @model_validator(mode="after")
    def chronological(self) -> Self:
        if self.finished_at < self.started_at:
            raise ValueError("Finish timestamp precedes start timestamp.")
        return self


class CheckResult(TimedRecord):
    id: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$")
    type: CheckType
    status: Status
    exit_code: int | None = None
    summary: str
    error: ErrorInfo | None = None
    stdout: str | None = None
    stderr: str | None = None
    output_truncated: bool = False

    @model_validator(mode="after")
    def valid_exit_code(self) -> Self:
        if self.type != "command" and self.exit_code is not None:
            raise ValueError("Only command checks have process exit codes.")
        if self.type == "command":
            if self.status == "passed" and self.exit_code != 0:
                raise ValueError("A passed command must have exit code 0.")
            if self.status == "failed" and (self.exit_code is None or self.exit_code == 0):
                raise ValueError("A failed command must have a nonzero exit code.")
        return self


class Artifact(Model):
    path: str
    size: StrictInt = Field(ge=0)
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")

    @field_validator("path")
    @classmethod
    def relative_path(cls, value: str) -> str:
        return portable_path(value)


class ArtifactManifest(Model):
    schema_version: Literal[1]
    artifacts: list[Artifact]

    @field_validator("schema_version", mode="before")
    @classmethod
    def integer_schema(cls, value: object) -> object:
        if type(value) is not int:
            raise ValueError("schema_version must be an integer.")
        return value

    @model_validator(mode="after")
    def sorted_unique(self) -> Self:
        paths = [item.path for item in self.artifacts]
        if paths != sorted(set(paths)):
            raise ValueError("Artifact paths must be sorted and unique.")
        return self


class GitState(Model):
    available: bool
    commit: str | None = Field(default=None, pattern=r"^(?:[a-f0-9]{40}|[a-f0-9]{64})$")
    dirty: bool | None = None
    reason: str | None = None


def readiness(checks: list[CheckResult], errors: list[ErrorInfo]) -> RunStatus:
    if any(check.status == "cancelled" for check in checks) or any(
        error.code == "cancelled" for error in errors
    ):
        return "cancelled"
    if errors or any(check.status == "error" for check in checks):
        return "error"
    if any(check.status != "passed" for check in checks):
        return "failed"
    return "passed"


class Evidence(TimedRecord):
    schema_version: Literal[1]
    ret_version: str
    run_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    project: Project
    status: RunStatus
    checks: list[CheckResult] = Field(min_length=1)
    artifacts: list[Artifact]
    git: GitState
    configuration_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    errors: list[ErrorInfo] = Field(default_factory=list)

    @field_validator("schema_version", mode="before")
    @classmethod
    def integer_schema(cls, value: object) -> object:
        if type(value) is not int:
            raise ValueError("schema_version must be an integer.")
        return value

    @model_validator(mode="after")
    def consistent(self) -> Self:
        identifiers = [check.id for check in self.checks]
        if len(set(identifiers)) != len(identifiers):
            raise ValueError("Duplicate check result identifiers.")
        ArtifactManifest(schema_version=1, artifacts=self.artifacts)
        if self.status != readiness(self.checks, self.errors):
            raise ValueError("Overall status contradicts individual outcomes.")
        return self
