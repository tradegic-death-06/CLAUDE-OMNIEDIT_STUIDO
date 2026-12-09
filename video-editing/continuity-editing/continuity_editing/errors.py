"""Exceptions shared by the continuity-editing validators, engine and CLI."""


class InputError(ValueError):
    """Raised when supplied input or a profile violates the documented contract."""
