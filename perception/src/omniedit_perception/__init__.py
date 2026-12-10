"""Perception bundles: video and audio turned into pictures and measurements."""
from .cli import main
from .engine import perceive, reading_guide
from .errors import PerceptionError

__version__ = "0.1.0"
__all__ = ["perceive", "reading_guide", "main", "PerceptionError"]
