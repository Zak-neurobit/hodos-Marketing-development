"""Input validation wrapper for API endpoints.

Provides validation functions that can be imported by tests.
"""

from api.security_validation import (
    sanitize_input,
    validate_api_input,
    validate_request_data,
)

# Make validation functions available at module level
__all__ = ["sanitize_input", "validate_api_input", "validate_request_data"]
