#!/usr/bin/env python3
"""Verify security headers implementation."""

import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

try:
    from backend.core.security import SecurityHeaders
    from backend.core.config_secure import Settings
    print("✅ Successfully imported SecurityHeaders and Settings")
    
    # Check if SecurityHeaders has required methods
    assert hasattr(SecurityHeaders, 'dispatch'), "SecurityHeaders missing dispatch method"
    assert hasattr(SecurityHeaders, 'add_security_headers'), "SecurityHeaders missing add_security_headers method"
    print("✅ SecurityHeaders has required methods")
    
    # Check settings
    settings = Settings()
    assert hasattr(settings, 'SECURITY_HEADERS_ENABLED'), "Settings missing SECURITY_HEADERS_ENABLED"
    assert hasattr(settings, 'SECURITY_HEADERS'), "Settings missing SECURITY_HEADERS"
    assert hasattr(settings, 'SECURITY_HSTS_MAX_AGE'), "Settings missing SECURITY_HSTS_MAX_AGE"
    print("✅ Security settings properly configured")
    
    # Check headers configuration
    expected_headers = [
        "X-Content-Type-Options",
        "X-Frame-Options", 
        "X-XSS-Protection",
        "Referrer-Policy",
        "Permissions-Policy"
    ]
    
    for header in expected_headers:
        assert header in settings.SECURITY_HEADERS, f"Missing {header} in SECURITY_HEADERS"
    print("✅ All required security headers configured")
    
    print("\n🎉 Security headers implementation verified successfully!")
    print("\nEnabled headers:")
    for header, value in settings.SECURITY_HEADERS.items():
        print(f"  - {header}: {value}")
    
except ImportError as e:
    print(f"❌ Import error: {e}")
    sys.exit(1)
except AssertionError as e:
    print(f"❌ Assertion error: {e}")
    sys.exit(1)
except Exception as e:
    print(f"❌ Unexpected error: {e}")
    sys.exit(1)