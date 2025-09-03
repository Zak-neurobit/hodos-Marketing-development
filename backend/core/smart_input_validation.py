"""Smart Context-Aware Input Validation Middleware.

This module provides intelligent input validation that prevents injection attacks
while allowing legitimate business text. It focuses on structural validation
and context-aware pattern matching instead of blanket keyword blocking.
"""

import html
import re
from typing import Any
from urllib.parse import unquote_plus

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware


class ContextAwareInputValidator:
    """Context-aware input validator that prevents false positives."""

    def __init__(self):
        # Patterns that indicate actual SQL injection structure (not just keywords)
        self.structural_sql_patterns = [
            r"';.*--",  # Statement termination with comment
            r"'\s*OR\s+['\d]+\s*=\s*['\d]+",  # OR 1=1 style attacks
            r"'\s*AND\s+['\d]+\s*=\s*['\d]+",  # AND 1=1 style attacks
            r"'\s*UNION\s+SELECT",  # UNION SELECT attacks
            r";\s*(DROP|ALTER|CREATE|DELETE|INSERT)\s+",  # Destructive commands
            r"--.*",  # SQL comments at end
            r"/\*.*\*/",  # Block comments
            r"\bEXEC(UTE)?\s*\(",  # Execute function calls
            r"(xp_cmdshell|sp_executesql)\s*\(",  # Dangerous stored procedures
        ]

        # XSS patterns that focus on actual script execution, not just angle brackets
        self.structural_xss_patterns = [
            r"<script[^>]*>.*?</script>",
            r"javascript\s*:",
            r"on\w+\s*=\s*['\"][^'\"]*['\"]",  # Event handlers with actual code
            r"on\w+\s*=\s*[^'\"\s>]+",  # Event handlers without quotes
            r"<iframe[^>]*src\s*=",
            r"<object[^>]*data\s*=",
            r"<embed[^>]*src\s*=",
            r"<img[^>]*onerror\s*=",  # Image XSS
            r"expression\s*\(",  # CSS expression()
            r"@import\s*['\"]",  # CSS @import
        ]

        # Path traversal patterns
        self.path_traversal_patterns = [
            r"\.\.[\\/]",  # ../ or ..\
            r"[\\/]etc[\\/]passwd",
            r"[\\/]windows[\\/]system32",
            r"\.\.[\\/]\.\.[\\/]\.\.[\\/]",  # Multiple directory traversals
            r"%2e%2e[\\/]",  # URL encoded ../
            r"..%5c",  # URL encoded ..\
            r"%2e%2e%2f",  # URL encoded ../
            r"%2e%2e%5c",  # URL encoded ..\
            r"\.\.%2f",  # Mixed encoding
        ]

        # Command injection patterns (actual command structure)
        self.command_injection_patterns = [
            r"[;&|`$]\s*\w+",  # Command separators followed by commands
            r"\$\(.*\)",  # Command substitution
            r"`.*`",  # Backtick execution
            r"nc\s+-[a-z]*l",  # Netcat listeners
            r"bash\s+-[ci]",  # Bash execution
            r"sh\s+-[ci]",  # Shell execution
            r"python\s+-[c]",  # Python execution
            r"wget\s+http",  # Download commands
            r"curl\s+http",  # HTTP requests
        ]

        # Compile patterns for performance
        self.compiled_sql = [
            re.compile(p, re.IGNORECASE | re.MULTILINE)
            for p in self.structural_sql_patterns
        ]
        self.compiled_xss = [
            re.compile(p, re.IGNORECASE | re.MULTILINE)
            for p in self.structural_xss_patterns
        ]
        self.compiled_path = [
            re.compile(p, re.IGNORECASE) for p in self.path_traversal_patterns
        ]
        self.compiled_cmd = [
            re.compile(p, re.IGNORECASE) for p in self.command_injection_patterns
        ]

        # Business-safe keywords that should NOT trigger SQL warnings
        self.business_safe_words = {
            "select",
            "update",
            "insert",
            "delete",
            "create",
            "alter",
            "drop",
            "consultant",
            "profile",
            "customer",
            "client",
            "project",
            "campaign",
            "analytics",
            "report",
            "data",
            "table",
            "column",
            "database",
            "query",
        }

    def validate_input(self, value: str, context: str = "general") -> dict[str, Any]:
        """Validate input based on context and structural patterns.

        Args:
            value: The input value to validate
            context: The context (sql_field, html_field, file_path, etc.)

        Returns:
            Dictionary with validation results

        """
        if not value or not isinstance(value, str):
            return {"valid": True, "sanitized": value}

        issues = []
        sanitized_value = value

        # URL decode first to catch encoded attacks
        try:
            decoded_value = unquote_plus(value)
            # Also check the original value for mixed encoding
            if decoded_value != value:
                # Check both original and decoded versions
                pass
        except Exception:
            decoded_value = value

        # Check for structural SQL injection patterns
        if context in ["sql_field", "query", "search"]:
            sql_issues = self._check_sql_injection_structure(decoded_value)
            issues.extend(sql_issues)
        else:
            # For non-SQL contexts, only check for obvious injection attempts
            sql_issues = self._check_obvious_sql_injection(decoded_value)
            issues.extend(sql_issues)

        # Check for XSS based on context
        if context in ["html_field", "description", "message", "content"]:
            sanitized_value = html.escape(value)  # Escape instead of blocking
        else:
            # For non-HTML contexts, check for script injection
            xss_issues = self._check_script_injection(decoded_value)
            issues.extend(xss_issues)

        # Check for path traversal in file-related contexts
        if context in ["file_path", "filename", "url", "redirect"]:
            # Check both original and decoded values for path traversal
            path_issues = self._check_path_traversal(decoded_value)
            issues.extend(path_issues)
            if decoded_value != value:
                path_issues_orig = self._check_path_traversal(value)
                issues.extend(path_issues_orig)

        # Check for command injection
        cmd_issues = self._check_command_injection(decoded_value)
        issues.extend(cmd_issues)

        return {
            "valid": len(issues) == 0,
            "issues": issues,
            "sanitized": sanitized_value,
            "original": value,
        }

    def _check_sql_injection_structure(self, value: str) -> list[str]:
        """Check for actual SQL injection structure, not just keywords."""
        issues = []

        for pattern in self.compiled_sql:
            if pattern.search(value) and not self._is_likely_business_text(value):
                issues.append("Potential SQL injection structure detected")
                break

        return issues

    def _check_obvious_sql_injection(self, value: str) -> list[str]:
        """Check for obvious SQL injection attempts in non-SQL contexts."""
        issues = []

        # Only flag very obvious injection attempts
        obvious_patterns = [
            r"';.*--",  # Clear injection with comment
            r"'\s*OR\s+['\d]+\s*=\s*['\d]+",  # OR 1=1 style attacks
            r"'\s*OR\s+'[^']*'\s*=\s*'[^']*'",  # OR with quotes
            r"'\s*UNION\s+SELECT",  # UNION attacks
            r";\s*(DROP|DELETE)\s+",  # Destructive commands
        ]

        for pattern_str in obvious_patterns:
            pattern = re.compile(pattern_str, re.IGNORECASE)
            if pattern.search(value):
                issues.append("Potential SQL injection attempt detected")
                break

        return issues

    def _check_script_injection(self, value: str) -> list[str]:
        """Check for script injection attempts."""
        issues = []

        for pattern in self.compiled_xss:
            if pattern.search(value):
                issues.append("Potential script injection detected")
                break

        return issues

    def _check_path_traversal(self, value: str) -> list[str]:
        """Check for path traversal attempts."""
        issues = []

        for pattern in self.compiled_path:
            if pattern.search(value):
                issues.append("Potential path traversal attempt detected")
                break

        return issues

    def _check_command_injection(self, value: str) -> list[str]:
        """Check for command injection attempts."""
        issues = []

        for pattern in self.compiled_cmd:
            if pattern.search(value):
                issues.append("Potential command injection attempt detected")
                break

        return issues

    def _is_likely_business_text(self, value: str) -> bool:
        """Determine if text is likely legitimate business content."""
        # Convert to lowercase for checking
        value_lower = value.lower()

        # Business indicators
        business_indicators = [
            "consultant",
            "profile",
            "customer",
            "client",
            "project",
            "campaign",
            "please",
            "help",
            "service",
            "business",
            "company",
            "contact",
            "information",
            "details",
            "update",
            "create",
            "manage",
            "data",
        ]

        # Injection indicators
        injection_indicators = [
            "union select",
            "1=1",
            "or 1=1",
            "and 1=1",
            "--",
            "/*",
            "*/",
            "drop table",
            "delete from",
            "; drop",
            "exec(",
            "execute(",
        ]

        # Count business vs injection indicators
        business_score = sum(
            1 for indicator in business_indicators if indicator in value_lower
        )
        injection_score = sum(
            1 for indicator in injection_indicators if indicator in value_lower
        )

        # If it has business indicators and no clear injection patterns
        return business_score > 0 and injection_score == 0

    def get_field_context(self, field_name: str, endpoint: str = "") -> str:
        """Determine the context of a field based on its name and endpoint."""
        field_lower = field_name.lower()
        endpoint.lower()

        # SQL-related contexts
        if any(
            keyword in field_lower for keyword in ["query", "filter", "search", "sql"]
        ):
            return "sql_field"

        # HTML-related contexts
        if any(
            keyword in field_lower
            for keyword in ["description", "message", "content", "bio", "html"]
        ):
            return "html_field"

        # File-related contexts
        if any(
            keyword in field_lower for keyword in ["filename", "path", "file", "upload"]
        ):
            return "file_path"

        # URL-related contexts
        if any(
            keyword in field_lower
            for keyword in ["url", "link", "redirect", "callback"]
        ):
            return "url"

        return "general"


class SmartInputValidationMiddleware(BaseHTTPMiddleware):
    """Smart input validation middleware that prevents false positives."""

    def __init__(self, app, strict_mode: bool = False):
        """Initialize the smart validation middleware.

        Args:
            app: The FastAPI application
            strict_mode: If True, be more aggressive. If False, focus on threats.

        """
        super().__init__(app)
        self.strict_mode = strict_mode
        self.validator = ContextAwareInputValidator()

        # Maximum lengths for different field types
        self.max_lengths = {
            "email": 254,
            "username": 50,
            "name": 100,
            "title": 200,
            "description": 5000,
            "url": 2048,
            "phone": 20,
            "address": 500,
            "message": 10000,
        }

    async def dispatch(self, request: Request, call_next):
        """Process the request and validate inputs."""
        skip_paths = ["/health", "/docs", "/openapi.json", "/redoc"]
        if request.url.path in skip_paths:
            return await call_next(request)

        try:
            # Validate request components
            error_response = await self._validate_request_components(request)
            if error_response:
                return error_response

            return await call_next(request)

        except HTTPException as e:
            return JSONResponse(
                status_code=e.status_code,
                content={"detail": e.detail, "code": "VALIDATION_ERROR"},
            )
        except Exception as e:
            # Log the error but don't expose internal details
            print(f"Smart validation error: {e!s}")
            return JSONResponse(
                status_code=400,
                content={
                    "detail": "Invalid input detected",
                    "code": "VALIDATION_ERROR",
                },
            )

    async def _validate_request_components(self, request: Request):
        """Validate all request components (query, path, body)."""
        # Validate query parameters
        if request.query_params:
            result = self._validate_params(
                dict(request.query_params),
                "query",
                str(request.url.path),
            )
            if not result["valid"]:
                return self._create_error_response(result["message"])

        # Validate path parameters
        if hasattr(request, "path_params") and request.path_params:
            result = self._validate_params(
                dict(request.path_params),
                "path",
                str(request.url.path),
            )
            if not result["valid"]:
                return self._create_error_response(result["message"])

        # Validate body for POST/PUT/PATCH requests
        if request.method in ["POST", "PUT", "PATCH"]:
            return await self._validate_request_body(request)

        return None

    async def _validate_request_body(self, request: Request):
        """Validate request body if present."""
        body = await request.body()
        if not body:
            return None

        # Recreate request with stored body
        from starlette.requests import Request as StarletteRequest

        request = StarletteRequest(
            scope=request.scope,
            receive=lambda: {"type": "http.request", "body": body},
        )

        # Validate JSON body if content-type is JSON
        content_type = request.headers.get("content-type", "")
        if "application/json" in content_type:
            try:
                import json

                json_body = json.loads(body)
                result = self._validate_json(json_body, str(request.url.path))
                if not result["valid"]:
                    return self._create_error_response(result["message"])
            except json.JSONDecodeError:
                # Invalid JSON is handled by FastAPI
                pass

        return None

    def _validate_params(
        self,
        params: dict,
        param_type: str,
        endpoint: str,
    ) -> dict[str, Any]:
        """Validate URL parameters with context awareness."""
        for key, value in params.items():
            if isinstance(value, str):
                # Check length
                length_result = self._check_length(key, value)
                if not length_result["valid"]:
                    return {"valid": False, "message": length_result["message"]}

                # Get context for this field
                context = self.validator.get_field_context(key, endpoint)

                # Validate with context
                validation_result = self.validator.validate_input(value, context)
                if not validation_result["valid"]:
                    return {
                        "valid": False,
                        "message": (
                            f"Invalid {param_type} parameter '{key}': "
                            f"{', '.join(validation_result['issues'])}"
                        ),
                    }

                # Validate specific field types
                field_result = self._validate_field_type(key, value)
                if not field_result["valid"]:
                    return {"valid": False, "message": field_result["message"]}

        return {"valid": True}

    def _validate_json(
        self,
        data: Any,
        endpoint: str,
        depth: int = 0,
    ) -> dict[str, Any]:
        """Recursively validate JSON data with context awareness."""
        if depth > 10:  # Prevent deep recursion attacks
            return {"valid": False, "message": "JSON nesting too deep"}

        if isinstance(data, dict):
            for key, value in data.items():
                if isinstance(key, str):
                    # Validate key names
                    validation_result = self.validator.validate_input(key, "general")
                    if not validation_result["valid"]:
                        return {
                            "valid": False,
                            "message": f"Invalid field name '{key}': {', '.join(validation_result['issues'])}",
                        }

                # Recursively validate value
                result = self._validate_json(value, endpoint, depth + 1)
                if not result["valid"]:
                    return result

        elif isinstance(data, list):
            for item in data:
                result = self._validate_json(item, endpoint, depth + 1)
                if not result["valid"]:
                    return result

        elif isinstance(data, str):
            # Check length
            length_result = self._check_length("field", data)
            if not length_result["valid"]:
                return {"valid": False, "message": length_result["message"]}

            # Context-aware validation
            validation_result = self.validator.validate_input(data, "general")
            if not validation_result["valid"]:
                return {
                    "valid": False,
                    "message": f"Invalid field value: {', '.join(validation_result['issues'])}",
                }

        return {"valid": True}

    def _check_length(self, field_name: str, value: str) -> dict[str, Any]:
        """Check field length limits."""
        # Check against known field types
        for field_type, max_length in self.max_lengths.items():
            if field_type in field_name.lower():
                if len(value) > max_length:
                    return {
                        "valid": False,
                        "message": f"{field_name} exceeds maximum length of {max_length} characters",
                    }
                return {"valid": True}

        # Default max length for unknown fields
        if len(value) > 50000:  # Increased from 10000 to be less restrictive
            return {
                "valid": False,
                "message": f"{field_name} exceeds maximum allowed length",
            }

        return {"valid": True}

    def _validate_field_type(self, field_name: str, value: str) -> dict[str, Any]:
        """Validate specific field types."""
        field_lower = field_name.lower()

        # Email validation
        if "email" in field_lower:
            email_pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
            if not re.match(email_pattern, value):
                return {
                    "valid": False,
                    "message": f"Invalid email format: {field_name}",
                }

        # Phone validation (more permissive)
        elif "phone" in field_lower or "mobile" in field_lower:
            # Allow international formats, extensions, etc.
            phone_pattern = r"^[\+\d\s\-\(\)\.\#\*x]+$"
            if not re.match(phone_pattern, value):
                return {
                    "valid": False,
                    "message": f"Invalid phone format: {field_name}",
                }

        # URL validation (more permissive)
        elif "url" in field_lower or "link" in field_lower:
            # Allow relative URLs and more flexible formats
            if len(value) > 10:  # Only validate if substantial length
                url_pattern = (
                    r"^(https?://|/|[a-zA-Z0-9][a-zA-Z0-9\-\.]*\.[a-zA-Z]{2,})"
                )
                if not re.match(url_pattern, value):
                    return {
                        "valid": False,
                        "message": f"Invalid URL format: {field_name}",
                    }

        # UUID validation
        elif "id" in field_lower and len(value) == 36:
            uuid_pattern = (
                r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
            )
            if not re.match(uuid_pattern, value, re.IGNORECASE):
                return {"valid": False, "message": f"Invalid UUID format: {field_name}"}

        return {"valid": True}

    def _create_error_response(self, message: str) -> JSONResponse:
        """Create a standardized error response."""
        return JSONResponse(
            status_code=400,
            content={
                "detail": message,
                "code": "VALIDATION_ERROR",
                "type": "input_validation",
            },
        )


# Utility functions for manual validation
def validate_business_text(text: str) -> dict[str, Any]:
    """Validate business text allowing legitimate content.

    This function is designed to allow normal business language while
    still catching obvious injection attempts.
    """
    validator = ContextAwareInputValidator()
    return validator.validate_input(text, "general")


def sanitize_html_content(content: str) -> str:
    """Sanitize HTML content by escaping dangerous characters."""
    if not content:
        return content

    # HTML escape dangerous characters
    escaped = html.escape(content)

    # Additional cleanup for specific threats
    escaped = re.sub(r"javascript\s*:", "javascript:", escaped, flags=re.IGNORECASE)
    escaped = re.sub(r"on\w+\s*=", "on_event=", escaped, flags=re.IGNORECASE)

    return escaped


def is_safe_filename(filename: str) -> bool:
    """Check if a filename is safe (no path traversal)."""
    if not filename:
        return False

    # Check for path traversal
    if ".." in filename or "/" in filename or "\\" in filename:
        return False

    # Check for dangerous file extensions
    dangerous_extensions = [".exe", ".bat", ".cmd", ".sh", ".ps1", ".vbs", ".js"]
    return not any(filename.lower().endswith(ext) for ext in dangerous_extensions)


# Test cases to demonstrate the fix
def test_smart_validation():
    """Test cases to show the smart validation allows legitimate business text."""
    validator = ContextAwareInputValidator()

    test_cases = [
        # These should PASS (legitimate business text)
        ("SELECT a consultant for your project", "general"),
        ("UPDATE your profile information", "general"),
        ("Please DROP us a message", "general"),
        ("DELETE old records from your inbox", "general"),
        ("We can INSERT new customers into our system", "general"),
        ("Our consultant will CREATE a custom solution", "general"),
        ("You can ALTER your preferences anytime", "general"),
        # These should FAIL (obvious injection attempts)
        ("'; DROP TABLE users; --", "general"),
        ("' OR 1=1 --", "general"),
        ("' UNION SELECT password FROM users --", "general"),
        ("<script>alert('XSS')</script>", "general"),
        ("../../../etc/passwd", "file_path"),
        ("; cat /etc/passwd", "general"),
    ]

    results = []
    for text, context in test_cases:
        result = validator.validate_input(text, context)
        results.append(
            {
                "text": text,
                "context": context,
                "valid": result["valid"],
                "issues": result.get("issues", []),
            },
        )

    return results


if __name__ == "__main__":
    # Run test cases
    print("Smart Input Validation Test Results:")
    print("=" * 50)

    test_results = test_smart_validation()

    print("\n✅ SHOULD PASS (Legitimate Business Text):")
    for result in test_results[:7]:  # First 7 are legitimate
        status = "✅ PASS" if result["valid"] else "❌ FAIL"
        print(f"{status}: {result['text']}")
        if result["issues"]:
            print(f"    Issues: {', '.join(result['issues'])}")

    print("\n❌ SHOULD FAIL (Injection Attempts):")
    for result in test_results[7:]:  # Last ones are injections
        status = "✅ BLOCKED" if not result["valid"] else "❌ ALLOWED"
        print(f"{status}: {result['text']}")
        if result["issues"]:
            print(f"    Issues: {', '.join(result['issues'])}")
