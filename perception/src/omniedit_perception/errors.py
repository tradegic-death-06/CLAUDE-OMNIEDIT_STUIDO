"""Typed failures for perception runs; they extend the media package errors."""
from media.errors import AnalysisError, DependencyError, MediaError


class PerceptionError(MediaError):
    """Invalid request, unreadable transcript, or an output directory that cannot be used."""


__all__ = ["AnalysisError", "DependencyError", "MediaError", "PerceptionError"]
