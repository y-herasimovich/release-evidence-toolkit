"""Versioned release configuration with closed, discriminated check types."""

import hashlib
from collections.abc import Hashable
from pathlib import Path
from typing import Annotated, Any, Literal, Self

import yaml
from pydantic import Field, StrictInt, ValidationError, field_validator
from pydantic import model_validator as validate_model

from ret.domain.base import Model, Project
from ret.domain.encoding import OutputEncoding
from ret.domain.graph import execution_order
from ret.domain.paths import portable_path, reject_links
from ret.errors import ConfigurationError, OperationError

MAX_CONFIG_BYTES = 1024 * 1024


class BaseCheck(Model):
    id: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$")
    depends_on: list[str] = Field(default_factory=list)

    @field_validator("depends_on")
    @classmethod
    def unique_dependencies(cls, value: list[str]) -> list[str]:
        if len(set(value)) != len(value):
            raise ValueError("Dependencies must be unique.")
        return value


class CommandCheck(BaseCheck):
    type: Literal["command"]
    command: list[str] = Field(min_length=1)
    timeout_seconds: StrictInt = Field(default=120, ge=1, le=86400)
    capture_output: bool = False
    output_encoding: OutputEncoding = "utf-8"
    max_output_bytes: StrictInt = Field(default=65536, ge=1, le=1048576)

    @field_validator("command")
    @classmethod
    def valid_arguments(cls, value: list[str]) -> list[str]:
        if not value[0] or any("\x00" in part for part in value):
            raise ValueError("Executable must be nonempty and arguments must not contain NUL.")
        return value


class FileCheck(BaseCheck):
    path: str

    @field_validator("path")
    @classmethod
    def valid_path(cls, value: str) -> str:
        return portable_path(value)


class RequiredFileCheck(FileCheck):
    type: Literal["required-file"]


class ForbiddenFileCheck(FileCheck):
    type: Literal["forbidden-file"]


class VersionMatchCheck(FileCheck):
    type: Literal["version-match"]


class ArtifactExistsCheck(BaseCheck):
    type: Literal["artifact-exists"]
    pattern: str

    @field_validator("pattern")
    @classmethod
    def valid_pattern(cls, value: str) -> str:
        return portable_path(value, glob=True)


class GitCleanCheck(BaseCheck):
    type: Literal["git-clean"]


Check = Annotated[
    CommandCheck
    | RequiredFileCheck
    | ForbiddenFileCheck
    | VersionMatchCheck
    | ArtifactExistsCheck
    | GitCleanCheck,
    Field(discriminator="type"),
]


class Output(Model):
    directory: str = ".ret/evidence"

    @field_validator("directory")
    @classmethod
    def valid_directory(cls, value: str) -> str:
        return portable_path(value)


class Configuration(Model):
    schema_version: StrictInt
    project: Project
    checks: list[Check] = Field(min_length=1)
    artifacts: list[str] = Field(default_factory=list)
    output: Output = Field(default_factory=Output)

    @field_validator("schema_version")
    @classmethod
    def supported_schema(cls, value: int) -> int:
        if value != 1:
            raise ValueError("Unsupported configuration schema_version; expected 1.")
        return value

    @field_validator("artifacts")
    @classmethod
    def valid_patterns(cls, value: list[str]) -> list[str]:
        return [portable_path(pattern, glob=True) for pattern in value]

    @validate_model(mode="after")
    def valid_graph(self) -> Self:
        identifiers = [check.id for check in self.checks]
        if len(set(identifiers)) != len(identifiers):
            raise ValueError("Check identifiers must be unique.")
        execution_order({check.id: check.depends_on for check in self.checks})
        return self


class UniqueSafeLoader(yaml.SafeLoader):
    """Reject duplicate mapping keys instead of silently choosing a value."""

    def construct_object(self, node: yaml.Node, deep: bool = False) -> Any:
        # PyYAML's built-in scalar constructors can raise Python conversion errors.
        # Scope normalization here, not around model validation or arbitrary code.
        if isinstance(node, yaml.ScalarNode):
            tag = node.tag.removeprefix("tag:yaml.org,2002:")
            if tag == "timestamp" and self.timestamp_regexp.match(node.value) is None:
                raise ConfigurationError("Invalid YAML timestamp scalar; use ISO date/time syntax.")
            if tag == "bool" and node.value.lower() not in self.bool_values:
                raise ConfigurationError("Invalid YAML boolean scalar; use true or false.")
            if tag in {"int", "float", "timestamp"}:
                try:
                    return super().construct_object(node, deep=deep)
                except (ValueError, OverflowError, IndexError) as exc:
                    if isinstance(exc, IndexError) and tag == "timestamp":
                        raise
                    raise ConfigurationError(
                        "Invalid YAML scalar; check numeric limits and numeric/date tag syntax."
                    ) from exc
        return super().construct_object(node, deep=deep)

    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict[Hashable, Any]:
        mapping: dict[Hashable, Any] = {}
        for key_node, value_node in node.value:
            if not isinstance(key_node, yaml.ScalarNode) or key_node.tag != "tag:yaml.org,2002:str":
                raise ConfigurationError("YAML mapping keys must be strings.")
            key = self.construct_scalar(key_node)
            if key in mapping:
                raise ConfigurationError("Duplicate YAML mapping key; keys must be unique.")
            mapping[key] = self.construct_object(value_node, deep=deep)
        return mapping


def load_configuration(path: Path) -> tuple[Configuration, str]:
    try:
        reject_links(path)
        if not path.is_file():
            raise ConfigurationError("Configuration must be an accessible regular file.")
        with path.open("rb") as stream:
            raw = stream.read(MAX_CONFIG_BYTES + 1)
        if len(raw) > MAX_CONFIG_BYTES:
            raise ConfigurationError("Configuration exceeds 1 MiB.")
        # Reject aliases: cyclic structures and expansion are unnecessary for this schema.
        decoded = raw.decode("utf-8")
        try:
            has_alias = any(
                isinstance(token, (yaml.AliasToken, yaml.AnchorToken))
                for token in yaml.scan(decoded)
            )
        except ValueError as exc:
            # PyYAML uses chr() for quoted Unicode escapes during scanning.
            raise ConfigurationError("Malformed YAML; check quoted Unicode escapes.") from exc
        if has_alias:
            raise ConfigurationError("YAML anchors and aliases are unsupported.")
        data = yaml.load(decoded, Loader=UniqueSafeLoader)
        config = Configuration.model_validate(data)
        return config, hashlib.sha256(raw).hexdigest()
    except ValidationError as exc:
        details = []
        for item in exc.errors(include_url=False, include_input=False):
            location = ".".join(str(part) for part in item["loc"]) or "configuration"
            message = item["msg"]
            if item["type"] in {"union_tag_invalid", "union_tag_not_found"}:
                message = "Missing or unknown check type; use a documented built-in type."
            details.append(f"{location}: {message}")
        raise ConfigurationError("Invalid configuration: " + "; ".join(details)) from exc
    except yaml.YAMLError as exc:
        location = ""
        if isinstance(exc, yaml.MarkedYAMLError) and exc.problem_mark is not None:
            mark = exc.problem_mark
            location = f" at line {mark.line + 1}, column {mark.column + 1}"
        raise ConfigurationError(
            f"Malformed YAML{location}; check mapping/list syntax and tags."
        ) from exc
    except (OSError, UnicodeError, RecursionError, OperationError) as exc:
        raise ConfigurationError(
            "Cannot read valid UTF-8 YAML configuration; check syntax and access."
        ) from exc
