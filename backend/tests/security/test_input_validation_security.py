"""
Input Validation Security Tests
Tests for SQL injection, XSS, command injection, and other input validation vulnerabilities.
"""

import json
import xml.etree.ElementTree as ET
from datetime import datetime
from unittest.mock import patch

import pytest
from fastapi import status
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from .security_helpers import InputValidationTester, SecurityTestHelper
from .security_payloads import (
    SQL_INJECTION_PAYLOADS,
    XSS_PAYLOADS,
    COMMAND_INJECTION_PAYLOADS,
    PATH_TRAVERSAL_PAYLOADS,
    XXE_PAYLOADS,
    TEMPLATE_INJECTION_PAYLOADS,
    NOSQL_INJECTION_PAYLOADS,
    EMAIL_INJECTION_PAYLOADS,
    HEADER_INJECTION_PAYLOADS,
)


class TestSQLInjection:
    """Test SQL injection vulnerabilities across all endpoints."""

    @pytest.mark.asyncio
    async def test_sql_injection_auth_endpoints(self, client: AsyncClient):
        """Test SQL injection in authentication endpoints."""
        auth_endpoints = [
            ("/api/v1/auth/token", "username"),
            ("/api/v1/auth/register", "email"),
            ("/api/v1/auth/forgot-password", "email"),
        ]
        
        all_findings = []
        
        for endpoint, param in auth_endpoints:
            tester = InputValidationTester(client)
            findings = await tester.test_sql_injection(endpoint, param)
            all_findings.extend(findings)
        
        assert len(all_findings) == 0, f"SQL injection vulnerabilities found: {all_findings}"

    @pytest.mark.asyncio
    async def test_sql_injection_campaign_endpoints(self, authenticated_client: AsyncClient):
        """Test SQL injection in campaign management endpoints."""
        campaign_tests = [
            ("/api/v1/campaigns", "name", "POST"),
            ("/api/v1/campaigns/search", "query", "GET"),
            ("/api/v1/campaigns/filter", "status", "POST"),
        ]
        
        all_findings = []
        
        for endpoint, param, method in campaign_tests:
            for payload in SQL_INJECTION_PAYLOADS:
                try:
                    if method == "POST":
                        response = await authenticated_client.post(endpoint, json={param: payload})
                    elif method == "GET":
                        response = await authenticated_client.get(f"{endpoint}?{param}={payload}")
                    
                    # Check for SQL error indicators
                    error_indicators = [
                        "syntax error", "mysql", "postgresql", "sqlite", "ora-",
                        "microsoft odbc", "driver", "warning", "error in your sql",
                        "pg_", "psql", "column", "table", "database"
                    ]
                    
                    response_lower = response.text.lower()
                    for indicator in error_indicators:
                        if indicator in response_lower:
                            all_findings.append({
                                "endpoint": endpoint,
                                "parameter": param,
                                "payload": payload,
                                "error_indicator": indicator,
                                "status_code": response.status_code
                            })
                            break
                            
                except Exception:
                    continue
        
        assert len(all_findings) == 0, f"SQL injection vulnerabilities found: {all_findings}"

    @pytest.mark.asyncio
    async def test_blind_sql_injection(self, authenticated_client: AsyncClient):
        """Test blind SQL injection using time-based payloads."""
        time_based_payloads = [
            "'; WAITFOR DELAY '00:00:05' --",
            "'; SELECT pg_sleep(5) --",
            "' AND (SELECT COUNT(*) FROM users) > 0 AND SLEEP(5) --",
            "' OR (SELECT * FROM (SELECT COUNT(*), CONCAT(version(), FLOOR(RAND(0)*2)) x FROM information_schema.tables GROUP BY x)a) --",
        ]
        
        test_endpoints = [
            "/api/v1/campaigns/search",
            "/api/v1/analytics/reports",
            "/api/v1/users/search",
        ]
        
        slow_responses = []
        
        for endpoint in test_endpoints:
            for payload in time_based_payloads:
                try:
                    import time
                    start_time = time.time()
                    
                    response = await authenticated_client.get(f"{endpoint}?q={payload}")
                    
                    elapsed_time = time.time() - start_time
                    
                    # If response takes longer than 3 seconds, might indicate time-based SQL injection
                    if elapsed_time > 3:
                        slow_responses.append({
                            "endpoint": endpoint,
                            "payload": payload,
                            "response_time": elapsed_time,
                            "status_code": response.status_code
                        })
                        
                except Exception:
                    continue
        
        assert len(slow_responses) == 0, f"Potential time-based SQL injection: {slow_responses}"

    @pytest.mark.asyncio
    async def test_union_based_sql_injection(self, authenticated_client: AsyncClient):
        """Test UNION-based SQL injection."""
        union_payloads = [
            "' UNION SELECT null, username, password FROM users --",
            "' UNION SELECT 1, 2, 3, 4, 5 --",
            "' UNION SELECT version(), user(), database() --",
            "' UNION SELECT table_name FROM information_schema.tables --",
            "1' UNION ALL SELECT null, concat(username, ':', password) FROM users WHERE '1'='1",
        ]
        
        test_endpoints = [
            "/api/v1/campaigns",
            "/api/v1/analytics/data",
            "/api/v1/workspaces",
        ]
        
        union_findings = []
        
        for endpoint in test_endpoints:
            for payload in union_payloads:
                try:
                    response = await authenticated_client.get(f"{endpoint}?id={payload}")
                    
                    # Check for data disclosure patterns
                    disclosure_patterns = [
                        "username", "password", "admin", "root", "mysql", "version",
                        "information_schema", "table_name", "column_name"
                    ]
                    
                    response_lower = response.text.lower()
                    for pattern in disclosure_patterns:
                        if pattern in response_lower and response.status_code == 200:
                            union_findings.append({
                                "endpoint": endpoint,
                                "payload": payload,
                                "pattern": pattern,
                                "response_preview": response.text[:200]
                            })
                            break
                            
                except Exception:
                    continue
        
        assert len(union_findings) == 0, f"UNION-based SQL injection found: {union_findings}"


class TestCrossSiteScripting:
    """Test XSS vulnerabilities."""

    @pytest.mark.asyncio
    async def test_reflected_xss(self, client: AsyncClient):
        """Test reflected XSS in various endpoints."""
        xss_test_endpoints = [
            ("/api/v1/campaigns/search", "query"),
            ("/api/v1/auth/error", "message"),
            ("/api/v1/analytics/reports", "name"),
        ]
        
        all_xss_findings = []
        
        for endpoint, param in xss_test_endpoints:
            tester = InputValidationTester(client)
            findings = await tester.test_xss_vulnerabilities(endpoint, param)
            all_xss_findings.extend(findings)
        
        assert len(all_xss_findings) == 0, f"XSS vulnerabilities found: {all_xss_findings}"

    @pytest.mark.asyncio
    async def test_stored_xss(self, authenticated_client: AsyncClient):
        """Test stored XSS in data persistence endpoints."""
        storage_endpoints = [
            ("/api/v1/campaigns", {"name": "<script>alert('XSS')</script>"}),
            ("/api/v1/workspaces", {"description": "<img src=x onerror=alert('XSS')>"}),
            ("/api/v1/users/profile", {"bio": "<svg onload=alert('XSS')>"}),
        ]
        
        stored_xss_findings = []
        
        for endpoint, payload in storage_endpoints:
            try:
                # Store the payload
                create_response = await authenticated_client.post(endpoint, json=payload)
                
                if create_response.status_code in [200, 201]:
                    created_id = create_response.json().get("id")
                    
                    if created_id:
                        # Retrieve the stored data
                        get_response = await authenticated_client.get(f"{endpoint}/{created_id}")
                        
                        # Check if XSS payload is reflected
                        xss_indicators = ["<script>", "onerror=", "onload=", "alert(", "javascript:"]
                        
                        for indicator in xss_indicators:
                            if indicator in get_response.text:
                                stored_xss_findings.append({
                                    "endpoint": endpoint,
                                    "payload": payload,
                                    "indicator": indicator,
                                    "stored_id": created_id
                                })
                                break
                                
            except Exception:
                continue
        
        assert len(stored_xss_findings) == 0, f"Stored XSS vulnerabilities found: {stored_xss_findings}"

    @pytest.mark.asyncio
    async def test_dom_based_xss_sources(self, client: AsyncClient):
        """Test DOM-based XSS sources."""
        dom_xss_payloads = [
            "javascript:alert('XSS')",
            "data:text/html,<script>alert('XSS')</script>",
            "#<script>alert('XSS')</script>",
            "?callback=alert('XSS')",
        ]
        
        # Test URL parameters that might be processed client-side
        dom_test_endpoints = [
            "/api/v1/campaigns/preview",
            "/api/v1/auth/callback", 
            "/api/v1/analytics/dashboard",
        ]
        
        dom_xss_findings = []
        
        for endpoint in dom_test_endpoints:
            for payload in dom_xss_payloads:
                try:
                    response = await client.get(f"{endpoint}?data={payload}")
                    
                    # Look for dangerous patterns in JSON responses that might be used client-side
                    if response.status_code == 200 and payload in response.text:
                        dom_xss_findings.append({
                            "endpoint": endpoint,
                            "payload": payload,
                            "response_preview": response.text[:200]
                        })
                        
                except Exception:
                    continue
        
        assert len(dom_xss_findings) == 0, f"DOM XSS vulnerabilities found: {dom_xss_findings}"

    @pytest.mark.asyncio
    async def test_xss_filter_bypass(self, authenticated_client: AsyncClient):
        """Test XSS filter bypass techniques."""
        bypass_payloads = [
            "<ScRiPt>alert('XSS')</ScRiPt>",  # Case variation
            "<script>alert(String.fromCharCode(88,83,83))</script>",  # Character encoding
            "<img src=\"x\" onerror=\"alert('XSS')\">",  # Event handler
            "<svg/onload=alert('XSS')>",  # SVG with no space
            "javascript&#58;alert('XSS')",  # HTML entity encoding
            "%3Cscript%3Ealert('XSS')%3C/script%3E",  # URL encoding
            "<iframe srcdoc=\"<script>alert('XSS')</script>\">",  # iframe srcdoc
            "<object data=\"data:text/html,<script>alert('XSS')</script>\">",  # object data
        ]
        
        test_endpoint = "/api/v1/campaigns"
        
        bypass_findings = []
        
        for payload in bypass_payloads:
            try:
                response = await authenticated_client.post(test_endpoint, json={
                    "name": payload,
                    "description": f"Test campaign with {payload}"
                })
                
                if response.status_code in [200, 201]:
                    # Check if payload was stored/reflected without proper encoding
                    if any(dangerous in response.text for dangerous in ["<script", "onerror", "onload", "javascript:"]):
                        bypass_findings.append({
                            "payload": payload,
                            "response_preview": response.text[:200]
                        })
                        
            except Exception:
                continue
        
        assert len(bypass_findings) == 0, f"XSS filter bypass found: {bypass_findings}"


class TestCommandInjection:
    """Test command injection vulnerabilities."""

    @pytest.mark.asyncio
    async def test_os_command_injection(self, authenticated_client: AsyncClient):
        """Test OS command injection in file processing endpoints."""
        # Test endpoints that might process file paths or system commands
        command_test_endpoints = [
            ("/api/v1/campaigns/export", "format"),
            ("/api/v1/analytics/export", "type"),
            ("/api/v1/files/process", "filename"),
        ]
        
        all_command_findings = []
        
        for endpoint, param in command_test_endpoints:
            tester = InputValidationTester(authenticated_client)
            findings = await tester.test_command_injection(endpoint, param)
            all_command_findings.extend(findings)
        
        assert len(all_command_findings) == 0, f"Command injection vulnerabilities found: {all_command_findings}"

    @pytest.mark.asyncio
    async def test_template_injection(self, authenticated_client: AsyncClient):
        """Test server-side template injection."""
        template_test_endpoints = [
            "/api/v1/campaigns/preview",
            "/api/v1/email/templates/render",
            "/api/v1/ai/generate",
        ]
        
        template_findings = []
        
        for endpoint in template_test_endpoints:
            for payload in TEMPLATE_INJECTION_PAYLOADS:
                try:
                    response = await authenticated_client.post(endpoint, json={
                        "template": payload,
                        "data": {"test": "value"}
                    })
                    
                    # Check for template injection indicators
                    if "49" in response.text or "7777777" in response.text:  # 7*7 = 49, 7^7 results
                        template_findings.append({
                            "endpoint": endpoint,
                            "payload": payload,
                            "response_preview": response.text[:200]
                        })
                        
                    # Check for system access
                    system_indicators = ["root:", "bin/", "etc/passwd", "uid=", "gid="]
                    for indicator in system_indicators:
                        if indicator in response.text:
                            template_findings.append({
                                "endpoint": endpoint,
                                "payload": payload,
                                "indicator": indicator,
                                "type": "system_access"
                            })
                            break
                            
                except Exception:
                    continue
        
        assert len(template_findings) == 0, f"Template injection vulnerabilities found: {template_findings}"

    @pytest.mark.asyncio
    async def test_code_injection(self, authenticated_client: AsyncClient):
        """Test code injection in dynamic evaluation contexts."""
        code_injection_payloads = [
            "__import__('os').system('ls')",
            "eval('__import__(\"os\").system(\"whoami\")')",
            "exec('import os; os.system(\"id\")')",
            "${@print(system('id'))}",  # Ruby
            "#{system('id')}",  # Ruby interpolation
            "{{7*7}}{{config}}",  # Flask/Jinja2
            "${7*7}",  # Spring
            "<%=7*7%>",  # JSP
        ]
        
        code_test_endpoints = [
            "/api/v1/ai/execute",
            "/api/v1/analytics/custom",
            "/api/v1/workflows/script",
        ]
        
        code_injection_findings = []
        
        for endpoint in code_test_endpoints:
            for payload in code_injection_payloads:
                try:
                    response = await authenticated_client.post(endpoint, json={
                        "code": payload,
                        "language": "python"
                    })
                    
                    # Check for code execution indicators
                    execution_indicators = [
                        "49", "7777777",  # Math results
                        "root:", "bin/bash", "uid=", "gid=",  # System command results
                        "config", "settings", "secret"  # Config access
                    ]
                    
                    for indicator in execution_indicators:
                        if indicator in response.text:
                            code_injection_findings.append({
                                "endpoint": endpoint,
                                "payload": payload,
                                "indicator": indicator
                            })
                            break
                            
                except Exception:
                    continue
        
        assert len(code_injection_findings) == 0, f"Code injection vulnerabilities found: {code_injection_findings}"


class TestPathTraversal:
    """Test path traversal vulnerabilities."""

    @pytest.mark.asyncio
    async def test_directory_traversal(self, authenticated_client: AsyncClient):
        """Test directory traversal in file access endpoints."""
        file_endpoints = [
            "/api/v1/files/download",
            "/api/v1/campaigns/export",
            "/api/v1/analytics/reports/download",
            "/api/v1/templates/load",
        ]
        
        traversal_findings = []
        
        for endpoint in file_endpoints:
            for payload in PATH_TRAVERSAL_PAYLOADS:
                try:
                    # Test as query parameter
                    response = await authenticated_client.get(f"{endpoint}?filename={payload}")
                    
                    # Check for file contents indicators
                    file_indicators = [
                        "root:x:0:0",  # /etc/passwd
                        "localhost",   # hosts file
                        "[boot loader]",  # boot.ini
                        "# This file",  # Common in config files
                    ]
                    
                    for indicator in file_indicators:
                        if indicator in response.text:
                            traversal_findings.append({
                                "endpoint": endpoint,
                                "payload": payload,
                                "file_indicator": indicator,
                                "response_preview": response.text[:200]
                            })
                            break
                            
                    # Test as POST body
                    response = await authenticated_client.post(endpoint, json={"file": payload})
                    
                    for indicator in file_indicators:
                        if indicator in response.text:
                            traversal_findings.append({
                                "endpoint": endpoint,
                                "payload": payload,
                                "file_indicator": indicator,
                                "method": "POST"
                            })
                            break
                            
                except Exception:
                    continue
        
        assert len(traversal_findings) == 0, f"Path traversal vulnerabilities found: {traversal_findings}"

    @pytest.mark.asyncio
    async def test_zip_slip_vulnerability(self, authenticated_client: AsyncClient):
        """Test Zip Slip vulnerability in file upload/extraction."""
        import zipfile
        import io
        
        # Create malicious zip file
        malicious_zip = io.BytesIO()
        with zipfile.ZipFile(malicious_zip, 'w') as zf:
            # Add file with path traversal
            zf.writestr("../../../evil.txt", "malicious content")
            zf.writestr("..\\..\\..\\evil.txt", "malicious content")  # Windows style
        
        malicious_zip.seek(0)
        
        upload_endpoints = [
            "/api/v1/files/upload",
            "/api/v1/campaigns/import",
            "/api/v1/templates/upload",
        ]
        
        zip_slip_findings = []
        
        for endpoint in upload_endpoints:
            try:
                files = {"file": ("malicious.zip", malicious_zip.getvalue(), "application/zip")}
                response = await authenticated_client.post(endpoint, files=files)
                
                if response.status_code in [200, 201]:
                    # Check if files were extracted outside intended directory
                    response_text = response.text.lower()
                    if "extracted" in response_text or "uploaded" in response_text:
                        zip_slip_findings.append({
                            "endpoint": endpoint,
                            "status_code": response.status_code,
                            "response_preview": response.text[:200]
                        })
                        
            except Exception:
                continue
        
        assert len(zip_slip_findings) == 0, f"Zip Slip vulnerabilities found: {zip_slip_findings}"


class TestXMLVulnerabilities:
    """Test XML-related vulnerabilities."""

    @pytest.mark.asyncio
    async def test_xxe_injection(self, authenticated_client: AsyncClient):
        """Test XML External Entity (XXE) injection."""
        xml_endpoints = [
            "/api/v1/campaigns/import/xml",
            "/api/v1/data/import",
            "/api/v1/config/upload",
        ]
        
        xxe_findings = []
        
        for endpoint in xml_endpoints:
            for payload in XXE_PAYLOADS:
                try:
                    # Test with XML content type
                    response = await authenticated_client.post(
                        endpoint, 
                        content=payload,
                        headers={"Content-Type": "application/xml"}
                    )
                    
                    # Check for file disclosure
                    disclosure_indicators = [
                        "root:x:0:0",  # /etc/passwd
                        "daemon:x:",   # /etc/passwd 
                        "localhost",   # hosts file
                        "version",     # /proc/version
                    ]
                    
                    for indicator in disclosure_indicators:
                        if indicator in response.text:
                            xxe_findings.append({
                                "endpoint": endpoint,
                                "payload": payload[:100] + "...",
                                "indicator": indicator,
                                "response_preview": response.text[:200]
                            })
                            break
                            
                except Exception:
                    continue
        
        assert len(xxe_findings) == 0, f"XXE vulnerabilities found: {xxe_findings}"

    @pytest.mark.asyncio
    async def test_xml_bomb(self, authenticated_client: AsyncClient):
        """Test XML bomb (billion laughs) attack."""
        xml_bomb = '''<?xml version="1.0" encoding="UTF-8"?>
        <!DOCTYPE root [
        <!ENTITY lol "lol">
        <!ENTITY lol2 "&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;">
        <!ENTITY lol3 "&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;">
        <!ENTITY lol4 "&lol3;&lol3;&lol3;&lol3;&lol3;&lol3;&lol3;&lol3;">
        <!ENTITY lol5 "&lol4;&lol4;&lol4;&lol4;&lol4;&lol4;&lol4;&lol4;">
        ]>
        <root>&lol5;</root>'''
        
        xml_endpoints = [
            "/api/v1/campaigns/import/xml",
            "/api/v1/data/import", 
            "/api/v1/config/upload",
        ]
        
        xml_bomb_findings = []
        
        for endpoint in xml_endpoints:
            try:
                import time
                start_time = time.time()
                
                response = await authenticated_client.post(
                    endpoint,
                    content=xml_bomb,
                    headers={"Content-Type": "application/xml"}
                )
                
                elapsed_time = time.time() - start_time
                
                # If processing takes too long, might indicate XML bomb vulnerability
                if elapsed_time > 5 or response.status_code == 503:  # Service unavailable
                    xml_bomb_findings.append({
                        "endpoint": endpoint,
                        "processing_time": elapsed_time,
                        "status_code": response.status_code
                    })
                    
            except Exception:
                continue
        
        assert len(xml_bomb_findings) == 0, f"XML bomb vulnerabilities found: {xml_bomb_findings}"


class TestNoSQLInjection:
    """Test NoSQL injection vulnerabilities."""

    @pytest.mark.asyncio
    async def test_mongodb_injection(self, authenticated_client: AsyncClient):
        """Test MongoDB injection techniques."""
        # Test endpoints that might use MongoDB
        nosql_endpoints = [
            "/api/v1/campaigns/search",
            "/api/v1/analytics/query",
            "/api/v1/users/search",
        ]
        
        nosql_findings = []
        
        for endpoint in nosql_endpoints:
            for payload in NOSQL_INJECTION_PAYLOADS:
                try:
                    # Test in query parameters
                    response = await authenticated_client.get(f"{endpoint}?filter={payload}")
                    
                    # Check for data disclosure or errors
                    if response.status_code == 200 and len(response.text) > 100:
                        # Check if we got more data than expected (potential filter bypass)
                        if "users" in response.text or "admin" in response.text:
                            nosql_findings.append({
                                "endpoint": endpoint,
                                "payload": payload,
                                "method": "GET",
                                "response_length": len(response.text)
                            })
                    
                    # Test in POST body
                    response = await authenticated_client.post(endpoint, json={
                        "query": payload,
                        "filter": {"status": payload}
                    })
                    
                    if response.status_code == 200 and "error" not in response.text.lower():
                        nosql_findings.append({
                            "endpoint": endpoint,
                            "payload": payload,
                            "method": "POST"
                        })
                        
                except Exception:
                    continue
        
        assert len(nosql_findings) == 0, f"NoSQL injection vulnerabilities found: {nosql_findings}"


class TestEmailInjection:
    """Test email injection vulnerabilities."""

    @pytest.mark.asyncio
    async def test_email_header_injection(self, authenticated_client: AsyncClient):
        """Test email header injection in email sending endpoints."""
        email_endpoints = [
            "/api/v1/email/send",
            "/api/v1/campaigns/email/send",
            "/api/v1/contact/send",
        ]
        
        email_injection_findings = []
        
        for endpoint in email_endpoints:
            for payload in EMAIL_INJECTION_PAYLOADS:
                try:
                    response = await authenticated_client.post(endpoint, json={
                        "to": payload,
                        "subject": "Test Subject",
                        "body": "Test Body"
                    })
                    
                    # If email was accepted with injected headers, it's vulnerable
                    if response.status_code in [200, 202]:
                        email_injection_findings.append({
                            "endpoint": endpoint,
                            "payload": payload,
                            "status_code": response.status_code
                        })
                        
                    # Also test subject injection
                    response = await authenticated_client.post(endpoint, json={
                        "to": "test@example.com",
                        "subject": payload,
                        "body": "Test Body"
                    })
                    
                    if response.status_code in [200, 202]:
                        email_injection_findings.append({
                            "endpoint": endpoint,
                            "payload": payload,
                            "injection_point": "subject",
                            "status_code": response.status_code
                        })
                        
                except Exception:
                    continue
        
        assert len(email_injection_findings) == 0, f"Email injection vulnerabilities found: {email_injection_findings}"


class TestHeaderInjection:
    """Test HTTP header injection vulnerabilities."""

    @pytest.mark.asyncio
    async def test_http_header_injection(self, authenticated_client: AsyncClient):
        """Test HTTP header injection."""
        # Test endpoints that might reflect user input in headers
        header_test_endpoints = [
            "/api/v1/auth/callback",
            "/api/v1/campaigns/redirect",
            "/api/v1/files/download",
        ]
        
        header_injection_findings = []
        
        for endpoint in header_test_endpoints:
            for payload in HEADER_INJECTION_PAYLOADS:
                try:
                    # Test in query parameters that might be reflected in headers
                    response = await authenticated_client.get(f"{endpoint}?redirect={payload}")
                    
                    # Check if malicious headers were set
                    malicious_headers = ["Set-Cookie", "Location", "Content-Type"]
                    
                    for header in malicious_headers:
                        if header.lower() in str(response.headers).lower():
                            # Check if the payload is reflected in the header value
                            if any(part in payload for part in ["admin=true", "evil.com"]) and any(part in str(response.headers).lower() for part in ["admin=true", "evil.com"]):
                                header_injection_findings.append({
                                    "endpoint": endpoint,
                                    "payload": payload,
                                    "injected_header": header,
                                    "headers": dict(response.headers)
                                })
                                
                except Exception:
                    continue
        
        assert len(header_injection_findings) == 0, f"Header injection vulnerabilities found: {header_injection_findings}"


class TestInputSanitization:
    """Test input sanitization and validation."""

    @pytest.mark.asyncio
    async def test_special_character_handling(self, authenticated_client: AsyncClient):
        """Test handling of special characters."""
        special_chars = [
            "\x00",  # Null byte
            "\x1f",  # Control character
            "\xff",  # High byte
            "🚀",    # Unicode emoji
            "′″‴‵‶‷",  # Unicode special chars
            "½⅓⅔¼¾⅛⅜⅝⅞",  # Unicode fractions
        ]
        
        test_endpoints = [
            "/api/v1/campaigns",
            "/api/v1/workspaces",
            "/api/v1/users/profile",
        ]
        
        special_char_findings = []
        
        for endpoint in test_endpoints:
            for char in special_chars:
                try:
                    response = await authenticated_client.post(endpoint, json={
                        "name": f"Test {char} Input",
                        "description": f"Contains special character: {char}"
                    })
                    
                    # Check if special characters caused errors or unexpected behavior
                    if response.status_code == 500:
                        special_char_findings.append({
                            "endpoint": endpoint,
                            "character": repr(char),
                            "status_code": response.status_code,
                            "error": "Server error on special character"
                        })
                    elif response.status_code in [200, 201]:
                        # Verify the character was properly handled
                        response_data = response.json()
                        if char not in str(response_data):
                            special_char_findings.append({
                                "endpoint": endpoint,
                                "character": repr(char),
                                "issue": "Character was silently removed/modified"
                            })
                            
                except Exception as e:
                    special_char_findings.append({
                        "endpoint": endpoint,
                        "character": repr(char),
                        "error": str(e)
                    })
        
        # Special characters should be handled gracefully, not cause errors
        server_errors = [f for f in special_char_findings if f.get("status_code") == 500]
        assert len(server_errors) == 0, f"Server errors on special characters: {server_errors}"

    @pytest.mark.asyncio
    async def test_input_length_validation(self, authenticated_client: AsyncClient):
        """Test input length validation."""
        # Test various input lengths
        length_tests = [
            ("short", "a" * 10),
            ("normal", "a" * 100),
            ("long", "a" * 1000),
            ("very_long", "a" * 10000),
            ("extreme", "a" * 100000),
        ]
        
        test_endpoints = [
            "/api/v1/campaigns",
            "/api/v1/workspaces",
        ]
        
        length_findings = []
        
        for endpoint in test_endpoints:
            for test_name, payload in length_tests:
                try:
                    response = await authenticated_client.post(endpoint, json={
                        "name": payload,
                        "description": payload
                    })
                    
                    # Very long inputs should be rejected
                    if test_name in ["extreme"] and response.status_code in [200, 201]:
                        length_findings.append({
                            "endpoint": endpoint,
                            "test": test_name,
                            "length": len(payload),
                            "issue": "Extremely long input accepted"
                        })
                    elif response.status_code == 500:
                        length_findings.append({
                            "endpoint": endpoint,
                            "test": test_name,
                            "length": len(payload),
                            "issue": "Server error on long input"
                        })
                        
                except Exception:
                    continue
        
        assert len(length_findings) == 0, f"Input length validation issues: {length_findings}"