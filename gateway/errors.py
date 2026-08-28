"""Gateway errors for target portal interactions."""


class TargetValidationError(ValueError):
    """Invalid request payload for the target HTML form."""


class InvalidTargetCredentials(Exception):
    """Target portal rejected the supplied login credentials."""
