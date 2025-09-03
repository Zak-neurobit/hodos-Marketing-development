"""Debug middleware execution to find why headers aren't being added."""

import sys
sys.path.insert(0, '.')

from main import app
from fastapi.testclient import TestClient

def test_middleware_stack():
    """Test middleware stack execution."""
    
    print("\n=== MIDDLEWARE STACK DEBUG ===")
    print(f"Number of middleware: {len(app.middleware_stack)}")
    
    for idx, middleware in enumerate(app.middleware_stack):
        print(f"{idx}: {middleware}")
    
    # Test with client
    print("\n=== TESTING RESPONSE ===")
    client = TestClient(app)
    response = client.get("/health")
    
    print(f"Status: {response.status_code}")
    print(f"Headers: {dict(response.headers)}")
    
    # Check for security headers
    security_headers = [
        "strict-transport-security",
        "content-security-policy", 
        "x-content-type-options",
        "x-frame-options",
        "x-xss-protection",
        "referrer-policy",
        "permissions-policy"
    ]
    
    print("\n=== SECURITY HEADERS CHECK ===")
    for header in security_headers:
        value = response.headers.get(header)
        status = "✅" if value else "❌"
        print(f"{status} {header}: {value if value else 'MISSING'}")

if __name__ == "__main__":
    test_middleware_stack()