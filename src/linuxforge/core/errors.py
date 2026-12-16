"""Exception hierarchy. Messages must not contain secrets or unnecessary host details."""

from __future__ import annotations


class LinuxForgeError(Exception):
    """Base class for all LinuxForge errors."""


class DefinitionError(LinuxForgeError):
    """An experiment definition is malformed, unsafe or inconsistent (fail closed)."""

    def __init__(self, message: str, source: str | None = None) -> None:
        self.source = source
        super().__init__(f"{source}: {message}" if source else message)


class UnknownExperimentError(LinuxForgeError):
    """The requested experiment ID is not in the catalogue."""


class SafetyViolation(LinuxForgeError):
    """A request would cross a safety boundary (docs/safety-boundaries.md)."""


class OperationError(LinuxForgeError):
    """A registered operation failed while executing (environmental or input problem)."""


class OperationTimeout(LinuxForgeError):
    """A bounded operation exceeded its deadline."""


class RunInterrupted(LinuxForgeError):
    """SIGINT/SIGTERM received during a run."""

    def __init__(self, signal_name: str) -> None:
        self.signal_name = signal_name
        super().__init__(f"interrupted by {signal_name}")


class EvidenceError(LinuxForgeError):
    """Evidence could not be written or failed verification."""
