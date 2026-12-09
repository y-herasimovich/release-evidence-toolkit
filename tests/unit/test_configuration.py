from copy import deepcopy
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from ret.config import Configuration, load_configuration
from ret.domain.graph import execution_order
from ret.errors import ConfigurationError

BASE = {
    "schema_version": 1,
    "project": {"name": "synthetic", "version": "0.1.0"},
    "checks": [
        {"id": "tests", "type": "command", "command": ["synthetic-tool"], "timeout_seconds": 5}
    ],
}


@pytest.mark.parametrize(
    "mutation",
    [
        {"schema_version": 2},
        {"schema_version": True},
        {"schema_version": "1"},
        {"checks": []},
        {"unexpected": True},
        {"project": {"name": "synthetic"}},
        {"checks": [{"id": "a", "type": "unknown"}]},
        {"checks": [{"id": "a", "type": "command", "command": "echo no"}]},
        {"checks": [{"id": "a", "type": "command", "command": []}]},
        {"checks": [{"id": "a", "type": "required-file", "path": "../secret"}]},
        {
            "checks": [
                {"id": "a", "type": "required-file", "path": "file", "depends_on": ["missing"]}
            ]
        },
        {"checks": [{"id": "a", "type": "required-file", "path": "file", "depends_on": ["a"]}]},
        {"checks": [{"id": "a", "type": "required-file", "path": "file"}] * 2},
    ],
)
def test_invalid_configurations_are_rejected(mutation: dict) -> None:
    with pytest.raises((ValidationError, ConfigurationError)):
        Configuration.model_validate(BASE | mutation)


@pytest.mark.parametrize("timeout", [0, -1, 86401, 1.5, True, "30"])
def test_timeout_must_be_a_bounded_integer(timeout: object) -> None:
    data = deepcopy(BASE)
    data["checks"][0]["timeout_seconds"] = timeout
    with pytest.raises(ValidationError):
        Configuration.model_validate(data)


@pytest.mark.parametrize(
    "text",
    [
        "checks: [",
        "!!python/object/apply:os.system ['no']",
        "schema_version: 1\nschema_version: 1",
        "root: &loop [*loop]",
        "{[non_scalar]: value}",
    ],
)
def test_unsafe_or_malformed_yaml_is_rejected(tmp_path: Path, text: str) -> None:
    path = tmp_path / "release.yaml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ConfigurationError):
        load_configuration(path)


def test_validation_never_executes_configured_commands(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import subprocess
    import sys

    data = deepcopy(BASE)
    marker = tmp_path / "MUST_NOT_EXIST"
    data["checks"][0]["command"] = [
        sys.executable,
        "-c",
        f"from pathlib import Path; Path({str(marker)!r}).touch()",
    ]
    path = tmp_path / "release.yaml"
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    different = tmp_path / "different-cwd"
    different.mkdir()
    monkeypatch.chdir(different)

    def forbidden(*args, **kwargs):
        pytest.fail("Validation must not start any subprocess, regardless of cwd.")

    monkeypatch.setattr(subprocess, "Popen", forbidden)
    config, digest = load_configuration(path)
    assert config.checks[0].id == "tests"
    assert len(digest) == 64
    assert not marker.exists()


def test_unexpected_model_defects_are_not_hidden(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "release.yaml"
    path.write_text(yaml.safe_dump(BASE))

    def broken(*args, **kwargs):
        raise RuntimeError("synthetic programming defect")

    monkeypatch.setattr(Configuration, "model_validate", broken)
    with pytest.raises(RuntimeError, match="programming defect"):
        load_configuration(path)


def test_configuration_hash_tracks_exact_input_bytes(tmp_path: Path) -> None:
    path = tmp_path / "release.yaml"
    path.write_text(yaml.safe_dump(BASE), encoding="utf-8")
    _, first = load_configuration(path)
    path.write_text(path.read_text(encoding="utf-8") + "# changed\n", encoding="utf-8")
    _, second = load_configuration(path)
    assert first != second


def test_dependency_order_is_stable() -> None:
    assert execution_order(
        {"build": ["tests"], "license": [], "tests": [], "package": ["build"]}
    ) == ["license", "tests", "build", "package"]


@pytest.mark.parametrize("graph", [{"a": ["b"]}, {"a": ["b"], "b": ["a"]}, {"a": ["a"]}])
def test_invalid_graphs_are_actionable(graph: dict) -> None:
    with pytest.raises(ConfigurationError, match="dependency|cycle"):
        execution_order(graph)
