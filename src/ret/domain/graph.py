"""Stable dependency ordering, preserving declaration order among ready checks."""

from collections.abc import Mapping, Sequence

from ret.errors import ConfigurationError


def execution_order(dependencies: Mapping[str, Sequence[str]]) -> list[str]:
    for identifier, prerequisites in dependencies.items():
        missing = [item for item in prerequisites if item not in dependencies]
        if missing:
            raise ConfigurationError(f"Check '{identifier}' has unknown dependency '{missing[0]}'.")
    remaining = dict(dependencies)
    ordered: list[str] = []
    completed: set[str] = set()
    while remaining:
        ready = next((key for key, deps in remaining.items() if set(deps) <= completed), None)
        if ready is None:
            raise ConfigurationError("Dependency cycle among: " + ", ".join(remaining))
        ordered.append(ready)
        completed.add(ready)
        del remaining[ready]
    return ordered
