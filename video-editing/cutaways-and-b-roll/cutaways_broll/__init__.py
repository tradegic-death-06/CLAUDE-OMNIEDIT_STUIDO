"""Metadata-driven planning of cutaways and B-roll."""
from .engine import analyze_project
from .errors import EditorialError

__all__ = ["analyze_project", "EditorialError"]
__version__ = "2.0.0"
