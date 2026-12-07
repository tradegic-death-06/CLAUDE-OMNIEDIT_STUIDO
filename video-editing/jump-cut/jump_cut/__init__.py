"""Jump-cut analysis: risk scoring, treatments and cadence checks for same-setup cuts."""
from .engine import analyze, analyze_transition, main, markdown_report
from .errors import InputError
from .profiles import default_profile, load_profile, validate_profile
from .validation import validate_input

__version__ = "1.0.0"
__all__ = ["analyze", "analyze_transition", "markdown_report", "main", "InputError",
           "default_profile", "load_profile", "validate_profile", "validate_input"]
