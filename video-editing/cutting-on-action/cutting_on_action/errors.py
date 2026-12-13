"""Exceptions shared by the cutting-on-action validators, engine and CLI."""


class InputError(ValueError):
    """Raised when supplied input or a profile violates the documented contract."""
