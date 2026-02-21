from __future__ import annotations


class SecurityError(Exception):
    """Security-related error."""
    pass


class AuthorizationDenied(SecurityError):
    """Action denied due to insufficient authorization."""
    pass


class PolicyViolation(SecurityError):
    """Action violates security policy."""
    pass
