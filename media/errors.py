"""Typed failures for media inspection."""
class MediaError(RuntimeError):
    """Base class for expected media-tool and decoding failures."""

class DependencyError(MediaError):
    """An optional or external dependency is unavailable."""

class ProbeError(MediaError):
    """FFprobe could not inspect the supplied media."""

class AnalysisError(MediaError):
    """A media analysis operation failed."""
