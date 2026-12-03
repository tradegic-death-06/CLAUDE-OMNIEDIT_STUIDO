"""Metadata-driven editorial planning for cutaways and B-roll."""
from .engine import analyze_project
from .models import EditorialError

__all__ = ["analyze_project", "EditorialError"]
__version__ = "1.0.0"
