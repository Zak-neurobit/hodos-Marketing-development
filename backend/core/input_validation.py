"""Enterprise Input Validation and Sanitization for Law Firm Marketing Platform.

Comprehensive validation with legal industry specific requirements and PII protection.
"""

import html
import re
import unicodedata
from enum import Enum
from typing import Any, Optional

from fastapi import HTTPException, Request, status
from loguru import logger
from pydantic import BaseModel, Field
from starlette.middleware.base import BaseHTTPMiddleware


class ValidationSeverity(str, Enum):
    """Validation severity levels."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class DataClassification(str, Enum):
    """Data classification levels for law firms."""

    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    ATTORNEY_CLIENT_PRIVILEGED = "attorney_client_privileged"
    WORK_PRODUCT = "work_product"


class PIIType(str, Enum):
    """Types of personally identifiable information."""

    SSN = "ssn"
    CREDIT_CARD = "credit_card"
    PHONE_NUMBER = "phone_number"
    EMAIL = "email"
    DATE_OF_BIRTH = "date_of_birth"
    DRIVER_LICENSE = "driver_license"
    PASSPORT = "passport"
    BANK_ACCOUNT = "bank_account"
    TAX_ID = "tax_id"
    MEDICAL_ID = "medical_id"

    # Legal industry specific
    BAR_NUMBER = "bar_number"
    CASE_NUMBER = "case_number"
    CLIENT_ID = "client_id"
    COURT_ID = "court_id"


class ValidationResult(BaseModel):
    """Result of input validation."""

    is_valid: bool
    sanitized_input: Any
    violations: list[dict[str, Any]] = Field(default_factory=list)
    pii_detected: list[PIIType] = Field(default_factory=list)
    data_classification: DataClassification = DataClassification.PUBLIC
    severity: ValidationSeverity = ValidationSeverity.INFO

    def add_violation(
        self,
        field: str,
        violation_type: str,
        message: str,
        severity: ValidationSeverity = ValidationSeverity.ERROR,
        original_value: str | None = None,
    ):
        """Add a validation violation."""
        self.violations.append(
            {
                "field": field,
                "type": violation_type,
                "message": message,
                "severity": severity.value,
                "original_value": original_value[:50] + "..."
                if original_value and len(original_value) > 50
                else original_value,
            },
        )
        self.is_valid = False

        # Update overall severity
        severity_order = {
            ValidationSeverity.INFO: 0,
            ValidationSeverity.WARNING: 1,
            ValidationSeverity.ERROR: 2,
            ValidationSeverity.CRITICAL: 3,
        }
        if severity_order[severity] > severity_order[self.severity]:
            self.severity = severity


class EnterpriseInputValidator:
    """Enterprise-grade input validation and sanitization."""

    def __init__(self):
        # Regex patterns for various validations
        self.patterns = {
            # PII patterns
            "ssn": re.compile(r"\b\d{3}-?\d{2}-?\d{4}\b"),
            "credit_card": re.compile(r"\b(?:\d{4}[-\s]?){3}\d{4}\b"),
            "phone": re.compile(
                r"\b(?:\+?1[-.\s]?)?\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}\b",
            ),
            "email": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"),
            "date_of_birth": re.compile(
                r"\b(?:0[1-9]|1[0-2])[-/](?:0[1-9]|[12][0-9]|3[01])[-/](?:19|20)\d{2}\b",
            ),
            # Legal industry specific
            "bar_number": re.compile(r"\b[A-Z]{2,3}\d{4,8}\b"),  # State bar numbers
            "case_number": re.compile(
                r"\b(?:Case|No\.?|#)\s*:?\s*\d{2,4}[-/]\d{2,6}(?:[-/][A-Z]{1,3})?\b",
                re.IGNORECASE,
            ),
            "court_id": re.compile(r"\b\d{1,2}:\d{2}-[A-Z]{2}-\d{5,8}\b"),
            # Security threats
            "sql_injection": re.compile(
                r"(union|select|insert|update|delete|drop|create|alter|exec|execute|script|javascript|vbscript)",
                re.IGNORECASE,
            ),
            "xss": re.compile(
                r"(<script|<iframe|<object|<embed|<link|<meta|<form|javascript:|vbscript:|onload|onerror|onclick)",
                re.IGNORECASE,
            ),
            "path_traversal": re.compile(r"(\.\./|\.\.\\|%2e%2e%2f|%2e%2e%5c)"),
            "command_injection": re.compile(
                r"([;&|`$\(\)]|exec|eval|system|shell|cmd)",
                re.IGNORECASE,
            ),
            # File upload threats
            "dangerous_extensions": re.compile(
                r"\.(exe|bat|cmd|com|pif|scr|vbs|js|jar|app|deb|pkg|dmg|iso|msi|run)$",
                re.IGNORECASE,
            ),
            "double_extensions": re.compile(r"\.[^.]+\.[^.]+$"),
            # Data exfiltration attempts
            "base64": re.compile(
                r"(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?",
            ),
            "hex_encoded": re.compile(r"\\x[0-9a-fA-F]{2}"),
        }

        # HTML sanitization configuration
        self.allowed_tags = [
            "p",
            "br",
            "strong",
            "em",
            "u",
            "ol",
            "ul",
            "li",
            "h1",
            "h2",
            "h3",
            "h4",
            "h5",
            "h6",
            "blockquote",
            "a",
            "img",
            "table",
            "thead",
            "tbody",
            "tr",
            "th",
            "td",
        ]

        self.allowed_attributes = {
            "a": ["href", "title"],
            "img": ["src", "alt", "title", "width", "height"],
            "table": ["class"],
            "th": ["scope", "class"],
            "td": ["class", "colspan", "rowspan"],
        }

        self.allowed_protocols = ["http", "https", "mailto"]

        # Legal industry specific validation rules
        self.legal_validation_rules = {
            "client_name": {
                "min_length": 2,
                "max_length": 100,
                "allow_special_chars": ["-", ".", " ", "'"],
                "require_alphabetic": True,
            },
            "case_title": {
                "min_length": 5,
                "max_length": 200,
                "allow_special_chars": ["-", ".", " ", "'", ":", "v.", "vs."],
                "require_alphabetic": False,
            },
            "attorney_notes": {
                "min_length": 0,
                "max_length": 10000,
                "allow_html": True,
                "data_classification": DataClassification.ATTORNEY_CLIENT_PRIVILEGED,
            },
            "billing_description": {
                "min_length": 1,
                "max_length": 500,
                "allow_special_chars": ["-", ".", " ", "'", ":", ";"],
                "data_classification": DataClassification.CONFIDENTIAL,
            },
        }

    def validate_input(
        self,
        data: Any,
        field_name: str = "input",
        validation_rules: dict[str, Any] | None = None,
        context: Optional[dict[str, Any]] = None,
    ) -> ValidationResult:
        """Main validation entry point"""
        result = ValidationResult(is_valid=True, sanitized_input=data)

        try:
            # Skip validation for None values
            if data is None:
                return result

            # Get validation rules
            rules = validation_rules or self.legal_validation_rules.get(field_name, {})

            # Perform validation based on data type
            if isinstance(data, str):
                result = self._validate_string(data, field_name, rules, result)
            elif isinstance(data, dict):
                result = self._validate_dict(data, field_name, rules, result)
            elif isinstance(data, list):
                result = self._validate_list(data, field_name, rules, result)
            elif isinstance(data, int | float):
                result = self._validate_number(data, field_name, rules, result)
            else:
                # For other types, just check for basic security threats
                str_data = str(data)
                result = self._validate_string(str_data, field_name, rules, result)

            # Check for PII regardless of data type
            if isinstance(data, str):
                result = self._detect_pii(data, result)

            # Determine data classification
            result.data_classification = self._classify_data(
                data,
                field_name,
                result.pii_detected,
            )

            return result

        except Exception as e:
            logger.error(f"Validation error for field {field_name}: {e}")
            result.add_violation(
                field_name,
                "validation_error",
                f"Internal validation error: {e!s}",
                ValidationSeverity.CRITICAL,
            )
            return result

    def _validate_string(
        self,
        data: str,
        field_name: str,
        rules: dict[str, Any],
        result: ValidationResult,
    ) -> ValidationResult:
        """Validate string input."""
        original_data = data

        # Basic security checks first
        result = self._check_security_threats(data, field_name, result)
        if result.severity == ValidationSeverity.CRITICAL:
            return result

        # Length validation
        min_length = rules.get("min_length", 0)
        max_length = rules.get("max_length", 10000)

        if len(data) < min_length:
            result.add_violation(
                field_name,
                "min_length",
                f"Input must be at least {min_length} characters",
                ValidationSeverity.ERROR,
            )

        if len(data) > max_length:
            result.add_violation(
                field_name,
                "max_length",
                f"Input must not exceed {max_length} characters",
                ValidationSeverity.ERROR,
            )
            # Truncate if too long
            data = data[:max_length]

        # Character validation
        if rules.get("require_alphabetic", False):
            if not any(c.isalpha() for c in data):
                result.add_violation(
                    field_name,
                    "require_alphabetic",
                    "Input must contain at least one alphabetic character",
                    ValidationSeverity.ERROR,
                )

        # Special character validation
        allowed_special = rules.get("allow_special_chars", [])
        if allowed_special:
            for char in data:
                if not (char.isalnum() or char in allowed_special or char.isspace()):
                    result.add_violation(
                        field_name,
                        "invalid_character",
                        f"Character '{char}' is not allowed",
                        ValidationSeverity.WARNING,
                    )
                    # Remove invalid characters
                    data = data.replace(char, "")

        # HTML sanitization
        if rules.get("allow_html", False):
            data = self._sanitize_html(data)
        else:
            # Escape HTML entities
            data = html.escape(data)

        # Unicode normalization
        data = unicodedata.normalize("NFKC", data)

        # Trim whitespace
        data = data.strip()

        result.sanitized_input = data
        return result

    def _validate_dict(
        self,
        data: dict[str, Any],
        field_name: str,
        rules: dict[str, Any],
        result: ValidationResult,
    ) -> ValidationResult:
        """Validate dictionary input"""
        sanitized_dict = {}
        max_keys = rules.get("max_keys", 100)

        if len(data) > max_keys:
            result.add_violation(
                field_name,
                "max_keys_exceeded",
                f"Dictionary cannot have more than {max_keys} keys",
                ValidationSeverity.ERROR,
            )

        for key, value in data.items():
            # Validate key
            if not isinstance(key, str):
                result.add_violation(
                    field_name,
                    "invalid_key_type",
                    f"Dictionary key must be string, got {type(key)}",
                    ValidationSeverity.ERROR,
                )
                continue

            # Sanitize key
            clean_key = re.sub(r"[^\w\-_.]", "", key)[:50]  # Limit key length

            # Recursively validate value
            value_result = self.validate_input(
                value,
                f"{field_name}.{clean_key}",
                rules,
            )
            if not value_result.is_valid:
                result.violations.extend(value_result.violations)
                result.is_valid = False

            result.pii_detected.extend(value_result.pii_detected)
            sanitized_dict[clean_key] = value_result.sanitized_input

        result.sanitized_input = sanitized_dict
        return result

    def _validate_list(
        self,
        data: list[Any],
        field_name: str,
        rules: dict[str, Any],
        result: ValidationResult,
    ) -> ValidationResult:
        """Validate list input"""
        max_items = rules.get("max_items", 1000)

        if len(data) > max_items:
            result.add_violation(
                field_name,
                "max_items_exceeded",
                f"List cannot have more than {max_items} items",
                ValidationSeverity.ERROR,
            )
            data = data[:max_items]  # Truncate list

        sanitized_list = []
        for i, item in enumerate(data):
            item_result = self.validate_input(item, f"{field_name}[{i}]", rules)
            if not item_result.is_valid:
                result.violations.extend(item_result.violations)
                result.is_valid = False

            result.pii_detected.extend(item_result.pii_detected)
            sanitized_list.append(item_result.sanitized_input)

        result.sanitized_input = sanitized_list
        return result

    def _validate_number(
        self,
        data: int | float,
        field_name: str,
        rules: dict[str, Any],
        result: ValidationResult,
    ) -> ValidationResult:
        """Validate numeric input"""
        min_value = rules.get("min_value")
        max_value = rules.get("max_value")

        if min_value is not None and data < min_value:
            result.add_violation(
                field_name,
                "min_value",
                f"Value must be at least {min_value}",
                ValidationSeverity.ERROR,
            )

        if max_value is not None and data > max_value:
            result.add_violation(
                field_name,
                "max_value",
                f"Value must not exceed {max_value}",
                ValidationSeverity.ERROR,
            )
            # Clamp to max value
            data = min(data, max_value)

        result.sanitized_input = data
        return result

    def _check_security_threats(
        self,
        data: str,
        field_name: str,
        result: ValidationResult,
    ) -> ValidationResult:
        """Check for common security threats"""
        # SQL Injection
        if self.patterns["sql_injection"].search(data):
            result.add_violation(
                field_name,
                "sql_injection",
                "Potential SQL injection detected",
                ValidationSeverity.CRITICAL,
                data,
            )

        # XSS
        if self.patterns["xss"].search(data):
            result.add_violation(
                field_name,
                "xss",
                "Potential XSS attack detected",
                ValidationSeverity.CRITICAL,
                data,
            )

        # Path Traversal
        if self.patterns["path_traversal"].search(data):
            result.add_violation(
                field_name,
                "path_traversal",
                "Path traversal attempt detected",
                ValidationSeverity.CRITICAL,
                data,
            )

        # Command Injection
        if self.patterns["command_injection"].search(data):
            result.add_violation(
                field_name,
                "command_injection",
                "Potential command injection detected",
                ValidationSeverity.CRITICAL,
                data,
            )

        return result

    def _detect_pii(self, data: str, result: ValidationResult) -> ValidationResult:
        """Detect personally identifiable information."""
        pii_found = []

        # Check for various PII types
        if self.patterns["ssn"].search(data):
            pii_found.append(PIIType.SSN)

        if self.patterns["credit_card"].search(data):
            pii_found.append(PIIType.CREDIT_CARD)

        if self.patterns["phone"].search(data):
            pii_found.append(PIIType.PHONE_NUMBER)

        if self.patterns["email"].search(data):
            pii_found.append(PIIType.EMAIL)

        if self.patterns["date_of_birth"].search(data):
            pii_found.append(PIIType.DATE_OF_BIRTH)

        # Legal industry specific PII
        if self.patterns["bar_number"].search(data):
            pii_found.append(PIIType.BAR_NUMBER)

        if self.patterns["case_number"].search(data):
            pii_found.append(PIIType.CASE_NUMBER)

        if self.patterns["court_id"].search(data):
            pii_found.append(PIIType.COURT_ID)

        result.pii_detected.extend(pii_found)

        # Log PII detection
        if pii_found:
            logger.warning(f"PII detected in input: {[pii.value for pii in pii_found]}")

        return result

    def _classify_data(
        self,
        data: Any,
        field_name: str,
        pii_detected: list[PIIType],
    ) -> DataClassification:
        """Classify data based on content and context"""

        # Check for attorney-client privileged information
        if field_name in ["attorney_notes", "client_communication", "legal_advice"]:
            return DataClassification.ATTORNEY_CLIENT_PRIVILEGED

        # Check for work product
        if field_name in ["case_strategy", "legal_research", "trial_preparation"]:
            return DataClassification.WORK_PRODUCT

        # Check for confidential information based on PII
        sensitive_pii = [
            PIIType.SSN,
            PIIType.CREDIT_CARD,
            PIIType.DATE_OF_BIRTH,
            PIIType.DRIVER_LICENSE,
            PIIType.PASSPORT,
            PIIType.BANK_ACCOUNT,
        ]

        if any(pii in sensitive_pii for pii in pii_detected):
            return DataClassification.CONFIDENTIAL

        # Check for internal information
        internal_pii = [
            PIIType.EMAIL,
            PIIType.PHONE_NUMBER,
            PIIType.BAR_NUMBER,
            PIIType.CASE_NUMBER,
            PIIType.CLIENT_ID,
        ]

        if any(pii in internal_pii for pii in pii_detected):
            return DataClassification.INTERNAL

        # Default to public
        return DataClassification.PUBLIC

    def _sanitize_html(self, data: str) -> str:
        """Sanitize HTML content using built-in Python libraries."""
        import re

        # For legal industry security, we take a very conservative approach:
        # 1. Remove all HTML tags except explicitly allowed ones
        # 2. Escape all content to prevent XSS

        # First, escape all HTML to prevent XSS attacks
        sanitized = html.escape(data)

        # For law firm use, we only allow very basic formatting
        # Convert escaped versions of allowed tags back to HTML
        allowed_simple_tags = ["p", "br", "strong", "em", "b", "i", "u"]

        for tag in allowed_simple_tags:
            if tag in self.allowed_tags:
                # Convert &lt;tag&gt; back to <tag>
                sanitized = re.sub(
                    rf"&lt;{re.escape(tag)}&gt;",
                    f"<{tag}>",
                    sanitized,
                    flags=re.IGNORECASE,
                )
                # Convert &lt;/tag&gt; back to </tag>
                sanitized = re.sub(
                    rf"&lt;/{re.escape(tag)}&gt;",
                    f"</{tag}>",
                    sanitized,
                    flags=re.IGNORECASE,
                )

        # Handle line breaks specifically
        sanitized = re.sub(r"&lt;br\s*/&gt;", "<br/>", sanitized, flags=re.IGNORECASE)
        sanitized = re.sub(r"&lt;br&gt;", "<br>", sanitized, flags=re.IGNORECASE)

        # Remove any other HTML-like content that wasn't explicitly allowed
        sanitized = re.sub(r"&lt;[^&]*&gt;", "", sanitized)

        # Clean up multiple line breaks and whitespace
        sanitized = re.sub(r"\n\s*\n", "\n\n", sanitized)
        sanitized = sanitized.strip()

        return sanitized

    def validate_file_upload(
        self,
        filename: str,
        content: bytes,
        max_size: int = 10 * 1024 * 1024,  # 10MB
    ) -> ValidationResult:
        """Validate file uploads."""
        result = ValidationResult(
            is_valid=True, sanitized_input={"filename": filename, "content": content}
        )

        # Check file size
        if len(content) > max_size:
            result.add_violation(
                "file",
                "file_too_large",
                f"File size exceeds maximum of {max_size} bytes",
                ValidationSeverity.ERROR,
            )

        # Check filename
        if self.patterns["dangerous_extensions"].search(filename):
            result.add_violation(
                "filename",
                "dangerous_extension",
                "File extension is not allowed",
                ValidationSeverity.CRITICAL,
            )

        if self.patterns["double_extensions"].search(filename):
            result.add_violation(
                "filename",
                "double_extension",
                "Double file extensions are not allowed",
                ValidationSeverity.WARNING,
            )

        # Sanitize filename
        clean_filename = re.sub(r"[^\w\-_.]", "", filename)
        clean_filename = clean_filename[:255]  # Limit filename length

        result.sanitized_input["filename"] = clean_filename

        return result


class ValidationMiddleware(BaseHTTPMiddleware):
    """Middleware for automatic input validation."""

    def __init__(self, app):
        super().__init__(app)
        self.validator = EnterpriseInputValidator()
        self.excluded_paths = ["/health", "/docs", "/redoc", "/openapi.json"]

    async def dispatch(self, request: Request, call_next):
        """Process request validation."""
        # Skip validation for excluded paths
        if request.url.path in self.excluded_paths:
            return await call_next(request)

        # Skip validation for GET requests (no body to validate)
        if request.method == "GET":
            return await call_next(request)

        try:
            # Read and validate request body if present
            if request.headers.get("content-type", "").startswith("application/json"):
                body = await request.body()
                if body:
                    try:
                        import json

                        data = json.loads(body.decode())

                        # Validate the entire request body
                        validation_result = self.validator.validate_input(
                            data,
                            "request_body",
                            context={
                                "path": request.url.path,
                                "method": request.method,
                            },
                        )

                        if not validation_result.is_valid:
                            # Log validation failures
                            logger.warning(
                                f"Input validation failed for {request.url.path}: {validation_result.violations}",
                            )

                            # Check for critical violations
                            has_critical = any(
                                v["severity"] == "critical"
                                for v in validation_result.violations
                            )

                            if has_critical:
                                raise HTTPException(
                                    status_code=status.HTTP_400_BAD_REQUEST,
                                    detail={
                                        "error": "Input validation failed",
                                        "message": "Critical security violation detected",
                                        "violations": [
                                            v
                                            for v in validation_result.violations
                                            if v["severity"] == "critical"
                                        ],
                                    },
                                )

                        # Replace request body with sanitized version
                        sanitized_body = json.dumps(
                            validation_result.sanitized_input,
                        ).encode()

                        # Create new request with sanitized body
                        request._body = sanitized_body

                    except json.JSONDecodeError:
                        # Invalid JSON
                        raise HTTPException(
                            status_code=status.HTTP_400_BAD_REQUEST,
                            detail="Invalid JSON in request body",
                        )

            response = await call_next(request)
            return response

        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Validation middleware error: {e}")
            # Continue processing - don't block on validation errors
            return await call_next(request)


# Global validator instance
input_validator = EnterpriseInputValidator()
