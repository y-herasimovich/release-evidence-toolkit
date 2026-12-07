"""Errors safe to present without exposing host paths or command environments."""


class RetError(Exception):
    """Base application error."""


class ConfigurationError(RetError):
    """Invalid release configuration."""


class OperationError(RetError):
    """An operation could not be completed."""


class ArtifactNotFoundError(OperationError):
    """A configured artifact pattern matched no regular files."""


class VerificationError(RetError):
    """Evidence or referenced artifacts failed verification."""
