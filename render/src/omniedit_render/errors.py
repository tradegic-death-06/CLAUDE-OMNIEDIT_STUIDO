"""Typed errors raised by render operations."""

class RenderError(RuntimeError):
    """Base class for render failures."""


class DependencyError(RenderError):
    """A required FFmpeg executable is unavailable."""


class PlanError(RenderError):
    """An EDL cannot be safely represented by the current renderer."""


class VerificationError(RenderError):
    """A rendered output failed a required integrity check."""
