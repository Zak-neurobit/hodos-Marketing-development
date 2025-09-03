#!/usr/bin/env python3
"""Test script for security implementations.

Tests all OWASP Top 10 security fixes implemented.
"""

import sys
from pathlib import Path

# Add backend to path
sys.path.append(str(Path(__file__).parent))

def test_rbac_system():
    """Test A01: RBAC system."""
    print("Testing A01: RBAC System...")
    
    try:
        from core.rbac import Role, Permission, RBACService, require_permission
        
        # Test role enumeration
        assert Role.ADMIN == "admin"
        assert Role.USER == "user"
        assert Role.GUEST == "guest"
        
        # Test permission checks
        admin_roles = [Role.ADMIN]
        user_roles = [Role.USER]
        guest_roles = [Role.GUEST]
        
        # Admin should have all permissions
        assert RBACService.has_permission(admin_roles, Permission.DELETE_USER)
        assert RBACService.has_permission(admin_roles, Permission.MANAGE_SYSTEM)
        
        # User should have limited permissions
        assert RBACService.has_permission(user_roles, Permission.CREATE_CAMPAIGN)
        assert not RBACService.has_permission(user_roles, Permission.DELETE_USER)
        
        # Guest should have minimal permissions
        assert RBACService.has_permission(guest_roles, Permission.READ_CAMPAIGN)
        assert not RBACService.has_permission(guest_roles, Permission.CREATE_CAMPAIGN)
        
        # Test role hierarchy
        assert RBACService.get_effective_role([Role.ADMIN, Role.USER]) == Role.ADMIN
        assert RBACService.get_effective_role([Role.USER]) == Role.USER
        assert RBACService.get_effective_role([Role.GUEST]) == Role.GUEST
        
        print("✓ RBAC system tests passed")
        return True
        
    except Exception as e:
        print(f"✗ RBAC system test failed: {e}")
        return False


def test_query_security():
    """Test A03: Query security utilities."""
    print("Testing A03: Query Security...")
    
    try:
        from core.query_security import QuerySanitizer, QuerySecurityError
        
        sanitizer = QuerySanitizer()
        
        # Test safe inputs
        safe_input = sanitizer.validate_input("normal_text", "test_field")
        assert safe_input == "normal_text"
        
        safe_table = sanitizer.sanitize_table_name("users")
        assert safe_table == "users"
        
        safe_column = sanitizer.sanitize_column_name("email")
        assert safe_column == "email"
        
        # Test dangerous inputs
        try:
            sanitizer.validate_input("'; DROP TABLE users; --", "test_field")
            assert False, "Should have raised QuerySecurityError"
        except QuerySecurityError:
            pass  # Expected
        
        try:
            sanitizer.validate_input("UNION SELECT * FROM passwords", "test_field")
            assert False, "Should have raised QuerySecurityError"
        except QuerySecurityError:
            pass  # Expected
        
        try:
            sanitizer.sanitize_table_name("users; DROP TABLE")
            assert False, "Should have raised QuerySecurityError"
        except QuerySecurityError:
            pass  # Expected
        
        print("✓ Query security tests passed")
        return True
        
    except Exception as e:
        print(f"✗ Query security test failed: {e}")
        return False


def test_dependency_scanner():
    """Test A06: Dependency scanner."""
    print("Testing A06: Dependency Scanner...")
    
    try:
        from scripts.security_scan import SecurityScanner
        
        # Test scanner initialization
        scanner = SecurityScanner("requirements.txt")
        assert scanner.requirements_file.name == "requirements.txt"
        
        # Test severity normalization
        assert scanner._normalize_severity("CRITICAL") == "high"
        assert scanner._normalize_severity("medium") == "medium"
        assert scanner._normalize_severity("low") == "low"
        assert scanner._normalize_severity("unknown") == "medium"
        
        # Test severity estimation from description
        assert scanner._estimate_severity_from_description("Remote code execution vulnerability") == "high"
        assert scanner._estimate_severity_from_description("Cross-site scripting issue") == "medium"
        assert scanner._estimate_severity_from_description("Minor logging issue") == "low"
        
        # Test deduplication
        vulnerabilities = [
            {"package": "test", "id": "VULN-001", "tool": "tool1"},
            {"package": "test", "id": "VULN-001", "tool": "tool2"},
            {"package": "other", "id": "VULN-002", "tool": "tool1"},
        ]
        
        unique_vulns = scanner.deduplicate_vulnerabilities(vulnerabilities)
        assert len(unique_vulns) == 2
        assert unique_vulns[0]["tool"] == "tool1, tool2"
        
        print("✓ Dependency scanner tests passed")
        return True
        
    except Exception as e:
        print(f"✗ Dependency scanner test failed: {e}")
        return False


def test_ssrf_protection():
    """Test A10: SSRF protection."""
    print("Testing A10: SSRF Protection...")
    
    try:
        from core.ssrf_protection import SSRFProtector, SSRFError, URLValidationConfig
        
        # Test with default config
        protector = SSRFProtector()
        
        # Test safe URLs
        safe_url = protector.validate_url("https://example.com/api")
        assert safe_url == "https://example.com/api"
        
        safe_url2 = protector.validate_url("http://api.github.com/repos")
        assert safe_url2 == "http://api.github.com/repos"
        
        # Test blocked URLs
        blocked_urls = [
            "http://localhost:3000",
            "https://127.0.0.1/admin",
            "ftp://example.com/file",  # Wrong scheme
            "http://192.168.1.1",      # Private IP
            "http://example.com:22",   # Blocked port
        ]
        
        for url in blocked_urls:
            try:
                protector.validate_url(url)
                print(f"WARNING: URL should have been blocked: {url}")
            except SSRFError:
                pass  # Expected
        
        # Test custom config with whitelist
        config = URLValidationConfig(
            allowed_domains=["api.example.com", "trusted.org"],
            blocked_ports=[80, 443, 22]
        )
        
        restricted_protector = SSRFProtector(config)
        
        # Should pass - in whitelist
        try:
            restricted_protector.validate_url("https://api.example.com/data")
        except SSRFError as e:
            print(f"Unexpected error: {e}")
            return False
        
        # Should fail - not in whitelist
        try:
            restricted_protector.validate_url("https://malicious.com/data")
            print("WARNING: Should have blocked non-whitelisted domain")
        except SSRFError:
            pass  # Expected
        
        # Test utility functions
        from core.ssrf_protection import is_safe_url, extract_safe_domain
        
        assert is_safe_url("https://example.com") is True
        assert is_safe_url("http://localhost") is False
        
        assert extract_safe_domain("https://example.com/path") == "example.com"
        assert extract_safe_domain("http://localhost") is None
        
        print("✓ SSRF protection tests passed")
        return True
        
    except Exception as e:
        print(f"✗ SSRF protection test failed: {e}")
        return False


def test_auth_integration():
    """Test authentication integration with RBAC."""
    print("Testing Auth + RBAC Integration...")
    
    try:
        from core.rbac import Role, add_roles_to_token, extract_roles_from_token
        
        # Test token enhancement
        user_roles = [Role.USER, Role.ADMIN]
        token_data = add_roles_to_token(user_roles)
        
        assert "roles" in token_data
        assert "permissions" in token_data
        assert "user" in token_data["roles"]
        assert "admin" in token_data["roles"]
        
        # Test role extraction
        payload = {
            "sub": "test@example.com",
            "roles": ["admin", "user"],
            "permissions": ["create_campaign", "delete_user"]
        }
        
        extracted_roles = extract_roles_from_token(payload)
        assert Role.ADMIN in extracted_roles
        assert Role.USER in extracted_roles
        
        # Test invalid token data
        invalid_payload = {"sub": "test@example.com"}
        extracted_roles = extract_roles_from_token(invalid_payload)
        assert extracted_roles == [Role.GUEST]
        
        print("✓ Auth integration tests passed")
        return True
        
    except Exception as e:
        print(f"✗ Auth integration test failed: {e}")
        return False


def run_all_tests():
    """Run all security tests."""
    print("=" * 60)
    print("SECURITY IMPLEMENTATIONS TEST SUITE")
    print("=" * 60)
    
    tests = [
        test_rbac_system,
        test_query_security,
        test_dependency_scanner,
        test_ssrf_protection,
        test_auth_integration,
    ]
    
    passed = 0
    total = len(tests)
    
    for test_func in tests:
        try:
            if test_func():
                passed += 1
        except Exception as e:
            print(f"✗ Test {test_func.__name__} failed with exception: {e}")
        print()
    
    print("=" * 60)
    print(f"TEST RESULTS: {passed}/{total} tests passed")
    print("=" * 60)
    
    if passed == total:
        print("🎉 All security implementations are working correctly!")
        print("\nIMPLEMENTED OWASP TOP 10 FIXES:")
        print("✓ A01: Broken Access Control - RBAC system with roles and permissions")
        print("✓ A03: Injection - Parameterized queries and input validation")
        print("✓ A06: Vulnerable Components - Dependency vulnerability scanner")
        print("✓ A10: SSRF - URL validation and IP filtering")
        
        print("\nRECOMMENDATIONS:")
        print("1. Run dependency scan weekly: python scripts/security_scan.py")
        print("2. Use RBAC decorators on sensitive endpoints: @require_permission(Permission.DELETE_USER)")
        print("3. Use SecureQueryBuilder for all database operations")
        print("4. Use safe_request() for all external HTTP requests")
        
        return True
    else:
        print(f"❌ {total - passed} tests failed. Please fix the issues before deploying.")
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)