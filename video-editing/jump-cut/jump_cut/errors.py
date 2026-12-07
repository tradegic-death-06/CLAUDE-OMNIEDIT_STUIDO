"""Exceptions shared by the jump-cut validators, engine and CLI."""


class InputError(ValueError):
    """Raised when supplied input or a profile violates the documented contract."""
