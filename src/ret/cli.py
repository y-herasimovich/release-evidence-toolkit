"""CLI input and exit-code translation; business logic lives in separate modules."""

import sys
from enum import IntEnum
from io import TextIOWrapper
from pathlib import Path
from typing import Annotated, Any, NoReturn

import typer

from ret import __version__
from ret.config import load_configuration
from ret.domain.paths import project_root, reject_links, resolve_path
from ret.errors import ConfigurationError, OperationError, VerificationError
from ret.evidence.bundle import load_evidence
from ret.execution.workflow import run_workflow
from ret.reporting import json_report, markdown_report, terminal_text
from ret.verification import verify_bundle


def _configure_standard_streams() -> None:
    # Process-local wrappers only, including errors raised before command parsing.
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, TextIOWrapper):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")


class RetCLI(typer.Typer):
    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        _configure_standard_streams()
        return super().__call__(*args, **kwargs)


app = RetCLI(
    no_args_is_help=True,
    invoke_without_command=True,
    pretty_exceptions_enable=False,
    help="Run release checks and record local artifact integrity evidence.",
)


class ExitCode(IntEnum):
    OK = 0
    CHECK_FAILED = 1
    INVALID_CONFIGURATION = 2
    OPERATION_ERROR = 3
    VERIFICATION_FAILED = 4
    CANCELLED = 130


def fail(message: str, code: ExitCode) -> NoReturn:
    typer.echo(terminal_text(f"Error: {message}"), err=True)
    raise typer.Exit(code)


@app.callback()
def main(version: Annotated[bool, typer.Option("--version", is_eager=True)] = False) -> None:
    # Configure only this process's text wrappers, including redirected streams.
    # Windows console code pages and the caller's environment remain unchanged.
    _configure_standard_streams()
    if version:
        typer.echo(f"ret {__version__}")
        raise typer.Exit()


EXAMPLE_CONFIGURATION = """# RET schema 1. Configuration is trusted executable input.
# Review every command before running.
schema_version: 1
project:
  name: sample-project
  version: "0.1.0"
checks:
  - id: version
    type: version-match
    path: VERSION
  - id: license
    type: required-file
    path: LICENSE
  # Example argv, without a shell. Output is discarded unless explicitly enabled.
  # - id: tests
  #   type: command
  #   command: [python, -m, unittest, discover]
  #   timeout_seconds: 120
  #   capture_output: false
artifacts: []
output:
  directory: .ret/evidence
"""


@app.command()
def init(config: Annotated[Path, typer.Option("--config", "-c")] = Path("release.yaml")) -> None:
    """Create a documented, harmless example configuration without overwriting."""
    try:
        reject_links(config)
        with config.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(EXAMPLE_CONFIGURATION)
        typer.echo("Created example configuration. Add VERSION and LICENSE before running.")
    except FileExistsError:
        fail(
            "Configuration already exists; choose a different --config.",
            ExitCode.INVALID_CONFIGURATION,
        )
    except (OSError, OperationError):
        fail(
            "Cannot create configuration; check parent directory, access and links.",
            ExitCode.OPERATION_ERROR,
        )


def configuration_root(config: Path, root: Path | None) -> Path:
    selected = project_root(root if root is not None else config.absolute().parent)
    reject_links(config)
    if not resolve_path(config).is_relative_to(selected):
        raise ConfigurationError("Configuration must be inside the selected project root.")
    return selected


@app.command()
def validate(
    config: Annotated[Path, typer.Option("--config", "-c")] = Path("release.yaml"),
) -> None:
    """Validate configuration and dependencies without executing commands."""
    try:
        configuration, _ = load_configuration(config)
        typer.echo(f"Configuration valid: {len(configuration.checks)} checks; schema 1.")
    except ConfigurationError as exc:
        fail(str(exc), ExitCode.INVALID_CONFIGURATION)


@app.command()
def run(
    config: Annotated[Path, typer.Option("--config", "-c")] = Path("release.yaml"),
    root: Annotated[Path | None, typer.Option("--root")] = None,
) -> None:
    """Execute trusted checks sequentially and publish a new evidence bundle."""
    try:
        configuration, digest = load_configuration(config)
        selected = configuration_root(config, root)
        evidence, bundle = run_workflow(configuration, digest, selected)
        typer.echo(f"Release status: {evidence.status.upper()}")
        typer.echo(terminal_text(f"Evidence: {bundle.relative_to(selected).as_posix()}"))
        codes = {
            "passed": ExitCode.OK,
            "failed": ExitCode.CHECK_FAILED,
            "error": ExitCode.OPERATION_ERROR,
            "cancelled": ExitCode.CANCELLED,
        }
        raise typer.Exit(codes[evidence.status])
    except ConfigurationError as exc:
        fail(str(exc), ExitCode.INVALID_CONFIGURATION)
    except OperationError as exc:
        fail(str(exc), ExitCode.OPERATION_ERROR)
    except OSError:
        fail(
            "Operation failed; check project root, paths, output access and storage.",
            ExitCode.OPERATION_ERROR,
        )

    except KeyboardInterrupt:
        fail("Interrupted before evidence could be finalized.", ExitCode.CANCELLED)


@app.command()
def verify(bundle: Path, root: Annotated[Path, typer.Option("--root")]) -> None:
    """Verify recorded integrity against an explicit root without running checks."""
    try:
        evidence = verify_bundle(bundle, root)
        typer.echo(
            f"Integrity verified: {len(evidence.artifacts)} artifacts. "
            f"Recorded readiness: {evidence.status.upper()}."
        )
    except VerificationError as exc:
        fail(str(exc), ExitCode.VERIFICATION_FAILED)


@app.command()
def report(
    bundle: Path,
    format: Annotated[str, typer.Option("--format")] = "markdown",
    output: Annotated[Path | None, typer.Option("--output", "-o")] = None,
) -> None:
    """Render existing evidence as JSON or Markdown; never rerun checks."""
    if format not in {"json", "markdown"}:
        fail("--format must be json or markdown.", ExitCode.INVALID_CONFIGURATION)
    try:
        evidence = load_evidence(bundle)
        rendered = json_report(evidence) if format == "json" else markdown_report(evidence)
        if output is None:
            typer.echo(rendered, nl=False)
        else:
            reject_links(output)
            with output.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(rendered)
    except VerificationError as exc:
        fail(str(exc), ExitCode.VERIFICATION_FAILED)
    except OperationError as exc:
        fail(str(exc), ExitCode.OPERATION_ERROR)
    except OSError:
        fail(
            "Cannot create report; output must be a new accessible regular path.",
            ExitCode.OPERATION_ERROR,
        )
