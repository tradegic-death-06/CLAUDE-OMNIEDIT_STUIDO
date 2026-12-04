"""Stable input exception shared by the smash-cut CLI and adapters."""


class InputError(ValueError):
    """Raised when supplied smash-cut input violates its contract."""
