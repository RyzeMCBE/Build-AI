"""Public-safe provider failures; never put raw provider output in these messages."""


class ProviderError(RuntimeError):
    """A failure with a message safe to show to the authenticated owner."""


class InvalidPlanError(ProviderError):
    """A malformed plan that can be retried once."""
