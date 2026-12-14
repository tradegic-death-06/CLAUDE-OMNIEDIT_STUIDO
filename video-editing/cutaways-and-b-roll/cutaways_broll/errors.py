"""Exception type for invalid project input or configuration."""
from __future__ import annotations


class EditorialError(ValueError):
    """Raised when project metadata or profile configuration violates the contract."""
