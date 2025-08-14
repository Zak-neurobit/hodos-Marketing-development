"""Enhanced validation testing utilities for comprehensive API testing."""
import re
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Union
from decimal import Decimal
import json

from pydantic import BaseModel, ValidationError


class ValidationTestHelper:
    """Helper class for comprehensive validation testing."""
    
    @staticmethod
    def generate_edge_cases(field_type: str, field_name: str) -> List[Dict[str, Any]]:
        """Generate edge case test values for different field types."""
        edge_cases = {
            "string": [
                {"value": "", "description": "empty string"},
                {"value": " ", "description": "single space"},
                {"value": "  ", "description": "multiple spaces"},
                {"value": "\n\t", "description": "whitespace characters"},
                {"value": "a" * 10000, "description": "very long string"},
                {"value": "test@example.com<script>alert('xss')</script>", "description": "XSS attempt"},
                {"value": "'; DROP TABLE users; --", "description": "SQL injection attempt"},
                {"value": "テスト", "description": "Unicode characters"},
                {"value": "🔥💯🎉", "description": "emoji characters"},
                {"value": None, "description": "null value"},
            ],
            "email": [
                {"value": "invalid-email", "description": "missing @ symbol"},
                {"value": "@example.com", "description": "missing local part"},
                {"value": "test@", "description": "missing domain"},
                {"value": "test@.com", "description": "invalid domain"},
                {"value": "test..test@example.com", "description": "double dots"},
                {"value": "test@example..com", "description": "double dots in domain"},
                {"value": "test@sub.domain.example.com", "description": "valid subdomain"},
                {"value": "test+tag@example.com", "description": "plus addressing"},
                {"value": "a" * 255 + "@example.com", "description": "exceeds max length"},
            ],
            "number": [
                {"value": 0, "description": "zero"},
                {"value": -1, "description": "negative number"},
                {"value": 0.1, "description": "decimal"},
                {"value": 1e10, "description": "scientific notation"},
                {"value": float('inf'), "description": "infinity"},
                {"value": float('-inf'), "description": "negative infinity"},
                {"value": float('nan'), "description": "not a number"},
                {"value": "123", "description": "string number"},
                {"value": None, "description": "null value"},
                {"value": 9999999999999999999999, "description": "very large number"},
            ],
            "integer": [
                {"value": 0, "description": "zero"},
                {"value": -1, "description": "negative integer"},
                {"value": 2147483647, "description": "max 32-bit integer"},
                {"value": -2147483648, "description": "min 32-bit integer"},
                {"value": 9223372036854775807, "description": "max 64-bit integer"},
                {"value": 1.5, "description": "decimal (invalid)"},
                {"value": "123", "description": "string integer"},
                {"value": None, "description": "null value"},
            ],
            "boolean": [
                {"value": True, "description": "true"},
                {"value": False, "description": "false"},
                {"value": 1, "description": "truthy number"},
                {"value": 0, "description": "falsy number"},
                {"value": "true", "description": "string true"},
                {"value": "false", "description": "string false"},
                {"value": "yes", "description": "yes string"},
                {"value": "", "description": "empty string"},
                {"value": None, "description": "null value"},
            ],
            "date": [
                {"value": "2024-01-01", "description": "valid ISO date"},
                {"value": "2024-13-01", "description": "invalid month"},
                {"value": "2024-01-32", "description": "invalid day"},
                {"value": "01/01/2024", "description": "non-ISO format"},
                {"value": "2024", "description": "year only"},
                {"value": "not-a-date", "description": "invalid string"},
                {"value": datetime.now().isoformat(), "description": "datetime instead of date"},
                {"value": None, "description": "null value"},
            ],
            "datetime": [
                {"value": datetime.now().isoformat(), "description": "valid ISO datetime"},
                {"value": "2024-01-01T25:00:00", "description": "invalid hour"},
                {"value": "2024-01-01T12:60:00", "description": "invalid minute"},
                {"value": "2024-01-01T12:00:60", "description": "invalid second"},
                {"value": "2024-01-01", "description": "date only"},
                {"value": "12:00:00", "description": "time only"},
                {"value": "not-a-datetime", "description": "invalid string"},
                {"value": int(datetime.now().timestamp()), "description": "unix timestamp"},
                {"value": None, "description": "null value"},
            ],
            "array": [
                {"value": [], "description": "empty array"},
                {"value": [None], "description": "array with null"},
                {"value": ["a"] * 1000, "description": "very large array"},
                {"value": "not-an-array", "description": "string instead of array"},
                {"value": {"key": "value"}, "description": "object instead of array"},
                {"value": None, "description": "null value"},
                {"value": [1, "two", 3.0, True, None], "description": "mixed types"},
            ],
            "object": [
                {"value": {}, "description": "empty object"},
                {"value": {"": "empty key"}, "description": "empty string key"},
                {"value": {f"key{i}": i for i in range(1000)}, "description": "very large object"},
                {"value": "not-an-object", "description": "string instead of object"},
                {"value": [], "description": "array instead of object"},
                {"value": None, "description": "null value"},
                {"value": {"nested": {"deeply": {"nested": {"object": "value"}}}}, "description": "deeply nested"},
            ],
            "url": [
                {"value": "http://example.com", "description": "valid http URL"},
                {"value": "https://example.com", "description": "valid https URL"},
                {"value": "ftp://example.com", "description": "ftp protocol"},
                {"value": "javascript:alert('xss')", "description": "javascript protocol"},
                {"value": "example.com", "description": "missing protocol"},
                {"value": "http://", "description": "missing domain"},
                {"value": "http://localhost", "description": "localhost"},
                {"value": "http://127.0.0.1", "description": "IP address"},
                {"value": "http://example.com:8080/path?query=value#fragment", "description": "full URL"},
                {"value": "http://" + "a" * 2000 + ".com", "description": "very long domain"},
            ],
            "phone": [
                {"value": "+1234567890", "description": "valid international format"},
                {"value": "1234567890", "description": "missing country code"},
                {"value": "+1 (234) 567-8900", "description": "formatted number"},
                {"value": "123", "description": "too short"},
                {"value": "+1" + "2" * 20, "description": "too long"},
                {"value": "not-a-phone", "description": "invalid string"},
                {"value": None, "description": "null value"},
            ],
            "currency": [
                {"value": 0, "description": "zero amount"},
                {"value": -100, "description": "negative amount"},
                {"value": 0.01, "description": "smallest unit"},
                {"value": 0.001, "description": "sub-cent amount"},
                {"value": 999999999.99, "description": "very large amount"},
                {"value": "100.00", "description": "string amount"},
                {"value": Decimal("100.00"), "description": "decimal type"},
            ],
            "percentage": [
                {"value": 0, "description": "zero percent"},
                {"value": 100, "description": "hundred percent"},
                {"value": -10, "description": "negative percent"},
                {"value": 150, "description": "over hundred percent"},
                {"value": 0.5, "description": "decimal percent"},
                {"value": "50%", "description": "string with symbol"},
            ]
        }
        
        return edge_cases.get(field_type, [])
    
    @staticmethod
    def validate_required_fields(
        endpoint: str,
        required_fields: List[str],
        valid_data: Dict[str, Any],
        client,
        auth_headers: Dict[str, str]
    ) -> List[Dict[str, Any]]:
        """Test that all required fields are actually required."""
        results = []
        
        for field in required_fields:
            # Test missing field
            test_data = valid_data.copy()
            if field in test_data:
                del test_data[field]
                
            result = {
                "field": field,
                "test": "missing_required",
                "expected": "validation_error",
                "data": test_data
            }
            results.append(result)
            
            # Test null value
            test_data = valid_data.copy()
            test_data[field] = None
            
            result = {
                "field": field,
                "test": "null_value",
                "expected": "validation_error",
                "data": test_data
            }
            results.append(result)
        
        return results
    
    @staticmethod
    def validate_field_constraints(
        field_name: str,
        constraints: Dict[str, Any],
        valid_value: Any
    ) -> List[Dict[str, Any]]:
        """Generate test cases based on field constraints."""
        test_cases = []
        
        if "min_length" in constraints:
            test_cases.append({
                "constraint": "min_length",
                "value": "a" * (constraints["min_length"] - 1),
                "expected": "validation_error",
                "description": f"below min length {constraints['min_length']}"
            })
        
        if "max_length" in constraints:
            test_cases.append({
                "constraint": "max_length",
                "value": "a" * (constraints["max_length"] + 1),
                "expected": "validation_error",
                "description": f"above max length {constraints['max_length']}"
            })
        
        if "min_value" in constraints:
            test_cases.append({
                "constraint": "min_value",
                "value": constraints["min_value"] - 1,
                "expected": "validation_error",
                "description": f"below min value {constraints['min_value']}"
            })
        
        if "max_value" in constraints:
            test_cases.append({
                "constraint": "max_value",
                "value": constraints["max_value"] + 1,
                "expected": "validation_error",
                "description": f"above max value {constraints['max_value']}"
            })
        
        if "pattern" in constraints:
            # Generate invalid patterns
            pattern = constraints["pattern"]
            invalid_patterns = ValidationTestHelper._generate_invalid_patterns(pattern)
            for invalid in invalid_patterns:
                test_cases.append({
                    "constraint": "pattern",
                    "value": invalid,
                    "expected": "validation_error",
                    "description": f"invalid pattern: {invalid}"
                })
        
        if "enum" in constraints:
            test_cases.append({
                "constraint": "enum",
                "value": "invalid_enum_value",
                "expected": "validation_error",
                "description": f"not in enum {constraints['enum']}"
            })
        
        return test_cases
    
    @staticmethod
    def _generate_invalid_patterns(pattern: str) -> List[str]:
        """Generate strings that don't match the given regex pattern."""
        invalid_examples = []
        
        # Common patterns and their invalid examples
        pattern_invalids = {
            r"^\d+$": ["abc", "12a", "12.3", ""],
            r"^[A-Z]+$": ["abc", "ABC123", "abc", ""],
            r"^[a-z]+$": ["ABC", "abc123", "ABC", ""],
            r"^\w+$": ["test@", "test space", "test-hyphen", ""],
            r"^[A-Za-z0-9_-]+$": ["test@", "test space", "test.dot", ""],
            r"^\+?\d{10,15}$": ["123", "abc", "+123456789012345678", ""],
        }
        
        # Try to find matching pattern
        for p, invalids in pattern_invalids.items():
            if p in pattern:
                invalid_examples.extend(invalids)
                break
        
        # If no match, generate generic invalid examples
        if not invalid_examples:
            invalid_examples = ["", " ", "@#$%", "test space", "テスト"]
        
        return invalid_examples
    
    @staticmethod
    def validate_response_schema(
        response_data: Dict[str, Any],
        expected_schema: Dict[str, Any],
        path: str = ""
    ) -> List[str]:
        """Validate response data matches expected schema."""
        errors = []
        
        for field, field_schema in expected_schema.items():
            current_path = f"{path}.{field}" if path else field
            
            # Check field exists
            if field not in response_data:
                if field_schema.get("required", True):
                    errors.append(f"Missing required field: {current_path}")
                continue
            
            value = response_data[field]
            expected_type = field_schema.get("type")
            
            # Check type
            if expected_type:
                actual_type = type(value).__name__
                type_valid = False
                
                if expected_type == "string" and isinstance(value, str):
                    type_valid = True
                elif expected_type == "number" and isinstance(value, (int, float)):
                    type_valid = True
                elif expected_type == "integer" and isinstance(value, int):
                    type_valid = True
                elif expected_type == "boolean" and isinstance(value, bool):
                    type_valid = True
                elif expected_type == "array" and isinstance(value, list):
                    type_valid = True
                elif expected_type == "object" and isinstance(value, dict):
                    type_valid = True
                
                if not type_valid and value is not None:
                    errors.append(f"Invalid type for {current_path}: expected {expected_type}, got {actual_type}")
            
            # Recursively check nested objects
            if isinstance(value, dict) and "properties" in field_schema:
                nested_errors = ValidationTestHelper.validate_response_schema(
                    value,
                    field_schema["properties"],
                    current_path
                )
                errors.extend(nested_errors)
            
            # Check array items
            if isinstance(value, list) and "items" in field_schema:
                for i, item in enumerate(value):
                    if isinstance(item, dict) and "properties" in field_schema["items"]:
                        item_errors = ValidationTestHelper.validate_response_schema(
                            item,
                            field_schema["items"]["properties"],
                            f"{current_path}[{i}]"
                        )
                        errors.extend(item_errors)
        
        return errors


class SecurityTestHelper:
    """Helper class for security-focused testing."""
    
    # Common injection payloads
    XSS_PAYLOADS = [
        "<script>alert('XSS')</script>",
        "<img src=x onerror=alert('XSS')>",
        "<svg/onload=alert('XSS')>",
        "javascript:alert('XSS')",
        "<iframe src='javascript:alert(\"XSS\")'></iframe>",
        "'><script>alert(String.fromCharCode(88,83,83))</script>",
        "<input type=\"text\" value=\"\" onfocus=\"alert('XSS')\">",
        "<body onload=alert('XSS')>",
    ]
    
    SQL_INJECTION_PAYLOADS = [
        "'; DROP TABLE users; --",
        "' OR '1'='1",
        "' UNION SELECT * FROM users --",
        "'; DELETE FROM campaigns WHERE '1'='1",
        "admin'--",
        "' OR 1=1--",
        "1' AND '1'='1",
        "') OR ('1'='1",
    ]
    
    NOSQL_INJECTION_PAYLOADS = [
        '{"$ne": null}',
        '{"$gt": ""}',
        '{"$regex": ".*"}',
        '{"$where": "this.password == \'test\'"}',
        '{"username": {"$ne": null}, "password": {"$ne": null}}',
    ]
    
    PATH_TRAVERSAL_PAYLOADS = [
        "../../../etc/passwd",
        "..\\..\\..\\windows\\system32\\config\\sam",
        "....//....//....//etc/passwd",
        "%2e%2e%2f%2e%2e%2f%2e%2e%2fetc%2fpasswd",
        "..%252f..%252f..%252fetc%252fpasswd",
    ]
    
    COMMAND_INJECTION_PAYLOADS = [
        "; ls -la",
        "| whoami",
        "& dir",
        "`id`",
        "$(cat /etc/passwd)",
        "; cat /etc/passwd #",
    ]
    
    @staticmethod
    def generate_malicious_inputs(input_type: str = "all") -> List[Dict[str, Any]]:
        """Generate malicious input payloads for security testing."""
        payloads = []
        
        if input_type in ["all", "xss"]:
            for payload in SecurityTestHelper.XSS_PAYLOADS:
                payloads.append({
                    "type": "xss",
                    "payload": payload,
                    "description": "Cross-Site Scripting attempt"
                })
        
        if input_type in ["all", "sql"]:
            for payload in SecurityTestHelper.SQL_INJECTION_PAYLOADS:
                payloads.append({
                    "type": "sql_injection",
                    "payload": payload,
                    "description": "SQL Injection attempt"
                })
        
        if input_type in ["all", "nosql"]:
            for payload in SecurityTestHelper.NOSQL_INJECTION_PAYLOADS:
                payloads.append({
                    "type": "nosql_injection",
                    "payload": payload,
                    "description": "NoSQL Injection attempt"
                })
        
        if input_type in ["all", "path"]:
            for payload in SecurityTestHelper.PATH_TRAVERSAL_PAYLOADS:
                payloads.append({
                    "type": "path_traversal",
                    "payload": payload,
                    "description": "Path Traversal attempt"
                })
        
        if input_type in ["all", "command"]:
            for payload in SecurityTestHelper.COMMAND_INJECTION_PAYLOADS:
                payloads.append({
                    "type": "command_injection",
                    "payload": payload,
                    "description": "Command Injection attempt"
                })
        
        return payloads
    
    @staticmethod
    def check_security_headers(response_headers: Dict[str, str]) -> List[Dict[str, Any]]:
        """Check for security headers in response."""
        security_headers = {
            "X-Content-Type-Options": {
                "expected": "nosniff",
                "severity": "high",
                "description": "Prevents MIME type sniffing"
            },
            "X-Frame-Options": {
                "expected": ["DENY", "SAMEORIGIN"],
                "severity": "high",
                "description": "Prevents clickjacking attacks"
            },
            "X-XSS-Protection": {
                "expected": "1; mode=block",
                "severity": "medium",
                "description": "Enables XSS protection in older browsers"
            },
            "Strict-Transport-Security": {
                "expected_contains": "max-age=",
                "severity": "high",
                "description": "Enforces HTTPS connections"
            },
            "Content-Security-Policy": {
                "expected_contains": "default-src",
                "severity": "high",
                "description": "Controls resource loading"
            },
            "Referrer-Policy": {
                "expected": ["no-referrer", "strict-origin-when-cross-origin"],
                "severity": "medium",
                "description": "Controls referrer information"
            }
        }
        
        findings = []
        
        for header, config in security_headers.items():
            header_value = response_headers.get(header.lower())
            
            if not header_value:
                findings.append({
                    "header": header,
                    "status": "missing",
                    "severity": config["severity"],
                    "description": f"Missing security header: {config['description']}"
                })
            else:
                # Check expected value
                if "expected" in config:
                    expected = config["expected"]
                    if isinstance(expected, list):
                        if header_value not in expected:
                            findings.append({
                                "header": header,
                                "status": "incorrect",
                                "severity": config["severity"],
                                "actual": header_value,
                                "expected": expected,
                                "description": f"Incorrect value for {header}"
                            })
                    else:
                        if header_value != expected:
                            findings.append({
                                "header": header,
                                "status": "incorrect",
                                "severity": config["severity"],
                                "actual": header_value,
                                "expected": expected,
                                "description": f"Incorrect value for {header}"
                            })
                
                # Check contains
                elif "expected_contains" in config:
                    if config["expected_contains"] not in header_value:
                        findings.append({
                            "header": header,
                            "status": "incomplete",
                            "severity": config["severity"],
                            "actual": header_value,
                            "expected_contains": config["expected_contains"],
                            "description": f"Missing required content in {header}"
                        })
        
        return findings