"""Security input validation for API endpoints.

Provides comprehensive input validation against common attack vectors.
"""

import re
from typing import Any

# SQL injection patterns
SQL_INJECTION_PATTERNS = [
    r"(\bDROP\s+TABLE\b|\bDELETE\s+FROM\b|\bINSERT\s+INTO\b|\bUPDATE\s+\w+\s+SET\b|\bSELECT\s+.*\s+FROM\b)",
    r"(--|#|/\*|\*/)",
    r"(\bOR\b\s+['\"]?\w*['\"]?\s*=\s*['\"]?\w*['\"]?)",
    r"(\bUNION\b.*\bSELECT\b)",
    r"(\bEXEC\b|\bEXECUTE\b)",
    r"(;.*\bDROP\b|\bDELETE\b|\bINSERT\b|\bUPDATE\b)",
    r"(WAITFOR\s+DELAY|BENCHMARK\s*\(|SLEEP\s*\()",
]

# XSS patterns
XSS_PATTERNS = [
    r"<script[^>]*>.*?</script>",
    r"javascript:",
    r"on\w+\s*=",
    r"<iframe[^>]*>",
    r"<embed[^>]*>",
    r"<object[^>]*>",
    r"<img[^>]*onerror\s*=",
    r"<svg[^>]*onload\s*=",
]

# Command injection patterns
COMMAND_INJECTION_PATTERNS = [
    r"([;&|`]|\$\(|\|\|)",
    r"(&&|\|\||>>|<<)",
    r"(\bwhoami\b|\bls\b|\bcat\b|\brm\b|\bcp\b|\bmv\b)",
    r"(/etc/passwd|/etc/shadow)",
]

# Path traversal patterns
PATH_TRAVERSAL_PATTERNS = [
    r"\.\./",
    r"\.\.\%2[fF]/",
    r"\%2e\%2e/",
    r"\.\.\\",
    r"\.\.\%5[cC]",
]

# Field validation patterns
FIELD_PATTERNS = {
    "email": r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$",
    "username": r"^[a-zA-Z0-9_.-]+$",
    "url": r"^https?://[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
    "phone": r"^[\d\s\-\+\(\)]+$",
}

# Field length constraints
MIN_USERNAME_LENGTH = 3
MAX_USERNAME_LENGTH = 50
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128


def _check_patterns(value_str: str, patterns: list, flags: int = 0) -> bool:
    """Check if value matches any patterns.
    
    Args:
        value_str: String to check
        patterns: List of regex patterns
        flags: Regex flags
        
    Returns:
        True if any pattern matches
    """
    for pattern in patterns:
        if re.search(pattern, value_str, flags):
            return True
    return False


def _validate_field_format(value_str: str, field_type: str) -> bool:
    """Validate field-specific format.
    
    Args:
        value_str: String value to validate
        field_type: Type of field
        
    Returns:
        True if format is valid
    """
    if field_type == "username":
        if len(value_str) < MIN_USERNAME_LENGTH or len(value_str) > MAX_USERNAME_LENGTH:
            return False
        return bool(re.match(FIELD_PATTERNS["username"], value_str))
    
    if field_type == "password":
        value_len = len(value_str)
        return MIN_PASSWORD_LENGTH <= value_len <= MAX_PASSWORD_LENGTH
    
    if field_type in FIELD_PATTERNS:
        return bool(re.match(FIELD_PATTERNS[field_type], value_str))
    
    return True


def validate_api_input(value: Any, field_type: str = "text") -> bool:
    """Validate API input against common attack patterns.
    
    Args:
        value: Input value to validate
        field_type: Type of field (username, email, text, comment, etc.)
        
    Returns:
        True if input is safe, False if potentially malicious
    """
    if value is None:
        return True
    
    value_str = str(value).lower()
    
    # Check for injection attacks
    if _check_patterns(value_str, SQL_INJECTION_PATTERNS, re.IGNORECASE):
        return False
    
    if _check_patterns(value_str, COMMAND_INJECTION_PATTERNS):
        return False
    
    if _check_patterns(value_str, PATH_TRAVERSAL_PATTERNS):
        return False
    
    # Check XSS for text fields
    if field_type in ["text", "comment", "description", "content"]:
        if _check_patterns(value_str, XSS_PATTERNS, re.IGNORECASE):
            return False
    
    # Validate field-specific format
    return _validate_field_format(value_str, field_type)


def sanitize_input(value: str, field_type: str = "text") -> str:
    """Sanitize input by removing potentially dangerous characters.
    
    Args:
        value: Input value to sanitize
        field_type: Type of field
        
    Returns:
        Sanitized input string
    """
    if not value:
        return value
    
    # Remove dangerous patterns
    sanitizers = [
        (r"<[^>]*>", ""),  # HTML tags
        (r"(--|#|/\*|\*/)", ""),  # SQL comments
        (r"([;&|`$])", ""),  # Command injection chars
        (r"\.\.+[/\\]", ""),  # Path traversal
    ]
    
    for pattern, replacement in sanitizers:
        value = re.sub(pattern, replacement, value)
    
    # Field-specific sanitization
    field_sanitizers = {
        "username": r"[^a-zA-Z0-9_.-]",
        "email": r"[^a-zA-Z0-9._%+-@]",
        "phone": r"[^\d\s\-\+\(\)]",
    }
    
    if field_type in field_sanitizers:
        value = re.sub(field_sanitizers[field_type], "", value)
    
    return value.strip()


def validate_request_data(data: dict, schema: dict) -> tuple[bool, str]:
    """Validate request data against a schema.
    
    Args:
        data: Request data dictionary
        schema: Validation schema
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    for field, rules in schema.items():
        value = data.get(field)
        
        # Check required fields
        if rules.get("required") and value is None:
            return False, f"Missing required field: {field}"
        
        if value is None:
            continue
        
        # Validate input
        field_type = rules.get("type", "text")
        if not validate_api_input(value, field_type):
            return False, f"Invalid input in field: {field}"
        
        # Check length constraints
        value_len = len(str(value))
        min_len = rules.get("min_length")
        max_len = rules.get("max_length")
        
        if min_len and value_len < min_len:
            return False, f"Field {field} is too short"
        
        if max_len and value_len > max_len:
            return False, f"Field {field} is too long"
        
        # Check pattern
        pattern = rules.get("pattern")
        if pattern and not re.match(pattern, str(value)):
            return False, f"Field {field} format is invalid"
    
    return True, "Valid"


# Export main validation function for compatibility
__all__ = ["sanitize_input", "validate_api_input", "validate_request_data"]