class SupportAgentError(Exception):
    """Base exception for SupportOps agent failures."""


class LLMServiceError(SupportAgentError):
    """Raised when the upstream LLM provider fails."""


class UnauthorizedAccessError(SupportAgentError):
    """Raised when a customer attempts to access a resource they do not own."""
