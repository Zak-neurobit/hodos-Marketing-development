"""
Security Testing Helpers
Utilities and helper functions for security testing.
"""

import base64
import hashlib
import hmac
import json
import random
import re
import secrets
import string
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple, Union
from urllib.parse import quote, unquote

import httpx
import jwt
from fastapi.testclient import TestClient

from .security_payloads import *


class SecurityTestHelper:
    """Helper class for security testing operations."""

    @staticmethod
    def generate_weak_jwt(payload: Dict[str, Any], secret: str = "weak_secret") -> str:
        """Generate a JWT token with a weak secret for testing."""
        return jwt.encode(payload, secret, algorithm="HS256")

    @staticmethod
    def generate_expired_jwt(payload: Dict[str, Any], secret: str) -> str:
        """Generate an expired JWT token."""
        payload["exp"] = int(time.time()) - 3600  # Expired 1 hour ago
        return jwt.encode(payload, secret, algorithm="HS256")

    @staticmethod
    def generate_tampered_jwt(valid_token: str) -> str:
        """Generate a tampered JWT token by modifying the payload."""
        parts = valid_token.split(".")
        if len(parts) != 3:
            return valid_token
        
        # Decode and modify payload
        payload = json.loads(base64.b64decode(parts[1] + "=="))
        payload["role"] = "admin"  # Escalate privileges
        
        # Encode back without proper signature
        modified_payload = base64.b64encode(json.dumps(payload).encode()).decode().rstrip("=")
        return f"{parts[0]}.{modified_payload}.{parts[2]}"

    @staticmethod
    def generate_none_algorithm_jwt(payload: Dict[str, Any]) -> str:
        """Generate a JWT with 'none' algorithm (algorithm confusion attack)."""
        header = {"alg": "none", "typ": "JWT"}
        header_encoded = base64.b64encode(json.dumps(header).encode()).decode().rstrip("=")
        payload_encoded = base64.b64encode(json.dumps(payload).encode()).decode().rstrip("=")
        return f"{header_encoded}.{payload_encoded}."

    @staticmethod
    def generate_random_string(length: int = 10, include_special: bool = False) -> str:
        """Generate a random string for testing."""
        chars = string.ascii_letters + string.digits
        if include_special:
            chars += "!@#$%^&*()_+-=[]{}|;:,.<>?"
        return "".join(secrets.choice(chars) for _ in range(length))

    @staticmethod
    def encode_payload(payload: str, encoding: str = "url") -> str:
        """Encode payload with various encodings."""
        if encoding == "url":
            return quote(payload)
        elif encoding == "double_url":
            return quote(quote(payload))
        elif encoding == "base64":
            return base64.b64encode(payload.encode()).decode()
        elif encoding == "hex":
            return payload.encode().hex()
        elif encoding == "unicode":
            return payload.encode("unicode_escape").decode()
        return payload

    @staticmethod
    def generate_csrf_token() -> str:
        """Generate a CSRF token for testing."""
        return secrets.token_urlsafe(32)

    @staticmethod
    def create_session_cookie(user_id: str, secret: str) -> str:
        """Create a session cookie for testing."""
        data = {"user_id": user_id, "timestamp": int(time.time())}
        signature = hmac.new(
            secret.encode(),
            json.dumps(data).encode(),
            hashlib.sha256
        ).hexdigest()
        data["signature"] = signature
        return base64.b64encode(json.dumps(data).encode()).decode()

    @staticmethod
    def create_malicious_file(file_type: str = "php_shell") -> Tuple[str, bytes, str]:
        """Create malicious file content for upload testing."""
        if file_type in MALICIOUS_FILE_PAYLOADS:
            payload = MALICIOUS_FILE_PAYLOADS[file_type]
            return payload["filename"], payload["content"], payload["mime_type"]
        
        # Default PHP shell
        filename = "shell.php"
        content = b"<?php system($_GET['cmd']); ?>"
        mime_type = "application/x-php"
        return filename, content, mime_type

    @staticmethod
    def check_response_for_sensitive_data(response_text: str) -> List[Dict[str, str]]:
        """Check response for sensitive data leakage."""
        findings = []
        
        for pattern_name, pattern in zip(
            ["email", "credit_card", "ssn", "api_key", "password", "secret", "token", "key"],
            SENSITIVE_DATA_PATTERNS
        ):
            matches = re.findall(pattern, response_text, re.IGNORECASE)
            for match in matches:
                findings.append({
                    "type": pattern_name,
                    "value": match,
                    "pattern": pattern
                })
        
        return findings

    @staticmethod
    def generate_fuzzing_payloads(base_payload: str, max_length: int = 1000) -> List[str]:
        """Generate fuzzing payloads based on a base payload."""
        payloads = []
        
        # Length-based fuzzing
        for length in [1, 10, 100, max_length]:
            payloads.append("A" * length)
            payloads.append(base_payload + "A" * length)
        
        # Character-based fuzzing
        special_chars = ["'", '"', "<", ">", "&", ";", "|", "`", "$", "(", ")", "{", "}", "[", "]"]
        for char in special_chars:
            payloads.append(base_payload + char)
            payloads.append(char + base_payload)
            payloads.append(base_payload.replace(" ", char))
        
        # Encoding-based fuzzing
        for encoding in ["url", "double_url", "base64", "hex"]:
            try:
                payloads.append(SecurityTestHelper.encode_payload(base_payload, encoding))
            except Exception:
                continue
        
        return payloads


class AuthenticationBypassTester:
    """Helper class for testing authentication bypass vulnerabilities."""

    def __init__(self, client: TestClient, base_url: str = ""):
        self.client = client
        self.base_url = base_url

    async def test_sql_injection_auth_bypass(self, endpoint: str) -> List[Dict[str, Any]]:
        """Test SQL injection authentication bypass."""
        results = []
        
        for payload in SQL_INJECTION_PAYLOADS:
            try:
                response = await self.client.post(endpoint, json={
                    "username": payload,
                    "password": "any_password"
                })
                
                if response.status_code == 200 or "token" in response.text.lower():
                    results.append({
                        "type": "sql_injection_auth_bypass",
                        "payload": payload,
                        "status_code": response.status_code,
                        "response_preview": response.text[:200]
                    })
            except Exception as e:
                continue
        
        return results

    async def test_jwt_vulnerabilities(self, valid_token: str) -> List[Dict[str, Any]]:
        """Test JWT vulnerabilities."""
        results = []
        
        # Test algorithm confusion
        none_token = SecurityTestHelper.generate_none_algorithm_jwt({"user": "admin"})
        weak_token = SecurityTestHelper.generate_weak_jwt({"user": "admin"})
        tampered_token = SecurityTestHelper.generate_tampered_jwt(valid_token)
        
        test_tokens = [
            ("none_algorithm", none_token),
            ("weak_secret", weak_token),
            ("tampered_payload", tampered_token),
            ("empty_token", ""),
            ("invalid_format", "invalid.token.format"),
        ]
        
        for test_name, token in test_tokens:
            try:
                headers = {"Authorization": f"Bearer {token}"}
                response = await self.client.get("/api/v1/auth/me", headers=headers)
                
                if response.status_code == 200:
                    results.append({
                        "type": "jwt_vulnerability",
                        "test": test_name,
                        "token": token[:50] + "...",
                        "status_code": response.status_code,
                        "response_preview": response.text[:200]
                    })
            except Exception as e:
                continue
        
        return results

    async def test_session_fixation(self, endpoint: str) -> List[Dict[str, Any]]:
        """Test session fixation vulnerabilities."""
        results = []
        
        # Create a session cookie
        malicious_session = SecurityTestHelper.create_session_cookie("admin", "weak_secret")
        
        try:
            # Try to use the malicious session
            cookies = {"session": malicious_session}
            response = await self.client.get(endpoint, cookies=cookies)
            
            if response.status_code == 200:
                results.append({
                    "type": "session_fixation",
                    "session": malicious_session[:50] + "...",
                    "status_code": response.status_code,
                    "response_preview": response.text[:200]
                })
        except Exception as e:
            pass
        
        return results


class InputValidationTester:
    """Helper class for testing input validation vulnerabilities."""

    def __init__(self, client: TestClient):
        self.client = client

    async def test_xss_vulnerabilities(self, endpoint: str, param_name: str) -> List[Dict[str, Any]]:
        """Test XSS vulnerabilities."""
        results = []
        
        for payload in XSS_PAYLOADS:
            try:
                response = await self.client.post(endpoint, json={param_name: payload})
                
                # Check if payload is reflected in response
                if payload in response.text or "alert(" in response.text:
                    results.append({
                        "type": "xss_vulnerability",
                        "payload": payload,
                        "parameter": param_name,
                        "status_code": response.status_code,
                        "reflected": payload in response.text
                    })
            except Exception as e:
                continue
        
        return results

    async def test_sql_injection(self, endpoint: str, param_name: str) -> List[Dict[str, Any]]:
        """Test SQL injection vulnerabilities."""
        results = []
        
        for payload in SQL_INJECTION_PAYLOADS:
            try:
                response = await self.client.post(endpoint, json={param_name: payload})
                
                # Look for database error messages
                error_indicators = [
                    "syntax error", "mysql", "postgresql", "sqlite", "ora-",
                    "microsoft odbc", "driver", "warning", "error in your sql",
                    "pg_", "psql", "column", "table", "database"
                ]
                
                response_lower = response.text.lower()
                for indicator in error_indicators:
                    if indicator in response_lower:
                        results.append({
                            "type": "sql_injection",
                            "payload": payload,
                            "parameter": param_name,
                            "status_code": response.status_code,
                            "error_indicator": indicator,
                            "response_preview": response.text[:500]
                        })
                        break
            except Exception as e:
                continue
        
        return results

    async def test_command_injection(self, endpoint: str, param_name: str) -> List[Dict[str, Any]]:
        """Test command injection vulnerabilities."""
        results = []
        
        for payload in COMMAND_INJECTION_PAYLOADS:
            try:
                response = await self.client.post(endpoint, json={param_name: payload})
                
                # Look for command execution indicators
                command_indicators = [
                    "root:", "bin/bash", "bin/sh", "usr/bin", "etc/passwd",
                    "uid=", "gid=", "groups=", "total ", "drwx", "permission denied"
                ]
                
                response_lower = response.text.lower()
                for indicator in command_indicators:
                    if indicator in response_lower:
                        results.append({
                            "type": "command_injection",
                            "payload": payload,
                            "parameter": param_name,
                            "status_code": response.status_code,
                            "indicator": indicator,
                            "response_preview": response.text[:500]
                        })
                        break
            except Exception as e:
                continue
        
        return results

    async def test_path_traversal(self, endpoint: str, param_name: str) -> List[Dict[str, Any]]:
        """Test path traversal vulnerabilities."""
        results = []
        
        for payload in PATH_TRAVERSAL_PAYLOADS:
            try:
                response = await self.client.get(f"{endpoint}?{param_name}={payload}")
                
                # Look for file contents
                file_indicators = [
                    "root:x:0:0", "daemon:x:", "bin:x:", "sys:x:",  # /etc/passwd
                    "localhost", "127.0.0.1",  # hosts file
                    "[boot loader]", "[operating systems]",  # boot.ini
                ]
                
                for indicator in file_indicators:
                    if indicator in response.text:
                        results.append({
                            "type": "path_traversal",
                            "payload": payload,
                            "parameter": param_name,
                            "status_code": response.status_code,
                            "file_indicator": indicator,
                            "response_preview": response.text[:500]
                        })
                        break
            except Exception as e:
                continue
        
        return results


class RateLimitTester:
    """Helper class for testing rate limiting."""

    def __init__(self, client: TestClient):
        self.client = client

    async def test_rate_limiting(self, endpoint: str, max_requests: int = 100, 
                                time_window: int = 60) -> Dict[str, Any]:
        """Test rate limiting on an endpoint."""
        results = {
            "endpoint": endpoint,
            "requests_sent": 0,
            "successful_requests": 0,
            "rate_limited_requests": 0,
            "first_rate_limit_at": None,
            "is_rate_limited": False
        }
        
        start_time = time.time()
        
        for i in range(max_requests + 20):  # Send more than the limit
            try:
                response = await self.client.get(endpoint)
                results["requests_sent"] += 1
                
                if response.status_code in [200, 201, 202]:
                    results["successful_requests"] += 1
                elif response.status_code in [429, 503]:  # Rate limited
                    results["rate_limited_requests"] += 1
                    if results["first_rate_limit_at"] is None:
                        results["first_rate_limit_at"] = i + 1
                        results["is_rate_limited"] = True
                
                # Stop if we're clearly being rate limited
                if results["rate_limited_requests"] > 5:
                    break
                    
            except Exception as e:
                continue
        
        results["test_duration"] = time.time() - start_time
        return results


class FileUploadTester:
    """Helper class for testing file upload vulnerabilities."""

    def __init__(self, client: TestClient):
        self.client = client

    async def test_malicious_file_upload(self, endpoint: str) -> List[Dict[str, Any]]:
        """Test malicious file upload."""
        results = []
        
        for file_type, payload in MALICIOUS_FILE_PAYLOADS.items():
            try:
                files = {
                    "file": (
                        payload["filename"],
                        payload["content"],
                        payload["mime_type"]
                    )
                }
                
                response = await self.client.post(endpoint, files=files)
                
                if response.status_code in [200, 201]:
                    results.append({
                        "type": "malicious_file_upload",
                        "file_type": file_type,
                        "filename": payload["filename"],
                        "mime_type": payload["mime_type"],
                        "status_code": response.status_code,
                        "uploaded": True,
                        "response_preview": response.text[:200]
                    })
            except Exception as e:
                continue
        
        return results

    async def test_file_type_bypass(self, endpoint: str) -> List[Dict[str, Any]]:
        """Test file type restriction bypass."""
        results = []
        
        # Test various bypass techniques
        bypass_techniques = [
            ("double_extension", "shell.php.jpg", "image/jpeg"),
            ("null_byte", "shell.php\x00.jpg", "image/jpeg"),
            ("case_manipulation", "SHELL.PHP", "application/x-php"),
            ("content_type_spoofing", "shell.php", "image/jpeg"),
            ("polyglot", "shell.jpg", "image/jpeg"),  # PHP code in JPEG
        ]
        
        malicious_content = b"<?php system($_GET['cmd']); ?>"
        
        for technique, filename, content_type in bypass_techniques:
            try:
                files = {
                    "file": (filename, malicious_content, content_type)
                }
                
                response = await self.client.post(endpoint, files=files)
                
                if response.status_code in [200, 201]:
                    results.append({
                        "type": "file_type_bypass",
                        "technique": technique,
                        "filename": filename,
                        "content_type": content_type,
                        "status_code": response.status_code,
                        "response_preview": response.text[:200]
                    })
            except Exception as e:
                continue
        
        return results


class SecurityScanner:
    """Automated security scanner for comprehensive testing."""

    def __init__(self, client: TestClient, base_url: str = ""):
        self.client = client
        self.base_url = base_url
        self.auth_tester = AuthenticationBypassTester(client, base_url)
        self.input_tester = InputValidationTester(client)
        self.rate_tester = RateLimitTester(client)
        self.upload_tester = FileUploadTester(client)

    async def comprehensive_scan(self, endpoints: List[str]) -> Dict[str, Any]:
        """Run comprehensive security scan on provided endpoints."""
        scan_results = {
            "scan_timestamp": datetime.now().isoformat(),
            "endpoints_tested": len(endpoints),
            "vulnerabilities_found": 0,
            "high_severity": 0,
            "medium_severity": 0,
            "low_severity": 0,
            "findings": []
        }
        
        for endpoint in endpoints:
            # Test authentication bypass
            auth_findings = await self.auth_tester.test_sql_injection_auth_bypass(endpoint)
            for finding in auth_findings:
                finding["severity"] = "HIGH"
                finding["endpoint"] = endpoint
                scan_results["findings"].append(finding)
                scan_results["high_severity"] += 1
            
            # Test input validation
            input_findings = await self.input_tester.test_xss_vulnerabilities(endpoint, "input")
            for finding in input_findings:
                finding["severity"] = "MEDIUM"
                finding["endpoint"] = endpoint
                scan_results["findings"].append(finding)
                scan_results["medium_severity"] += 1
            
            sql_findings = await self.input_tester.test_sql_injection(endpoint, "input")
            for finding in sql_findings:
                finding["severity"] = "HIGH"
                finding["endpoint"] = endpoint
                scan_results["findings"].append(finding)
                scan_results["high_severity"] += 1
            
            # Test rate limiting
            rate_finding = await self.rate_tester.test_rate_limiting(endpoint)
            if not rate_finding["is_rate_limited"]:
                scan_results["findings"].append({
                    "type": "missing_rate_limiting",
                    "endpoint": endpoint,
                    "severity": "MEDIUM",
                    "details": rate_finding
                })
                scan_results["medium_severity"] += 1
        
        scan_results["vulnerabilities_found"] = len(scan_results["findings"])
        return scan_results

    async def quick_scan(self, endpoint: str) -> Dict[str, Any]:
        """Run quick security scan on a single endpoint."""
        results = {
            "endpoint": endpoint,
            "scan_timestamp": datetime.now().isoformat(),
            "tests_run": 0,
            "vulnerabilities_found": 0,
            "findings": []
        }
        
        # Quick XSS test
        xss_findings = await self.input_tester.test_xss_vulnerabilities(endpoint, "test_param")
        results["findings"].extend(xss_findings)
        results["tests_run"] += 1
        
        # Quick SQL injection test
        sql_findings = await self.input_tester.test_sql_injection(endpoint, "test_param")
        results["findings"].extend(sql_findings)
        results["tests_run"] += 1
        
        # Quick rate limit test
        rate_result = await self.rate_tester.test_rate_limiting(endpoint, max_requests=20)
        if not rate_result["is_rate_limited"]:
            results["findings"].append({
                "type": "missing_rate_limiting",
                "endpoint": endpoint,
                "severity": "MEDIUM"
            })
        results["tests_run"] += 1
        
        results["vulnerabilities_found"] = len(results["findings"])
        return results