"""Test security headers middleware implementation."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from fastapi.middleware.cors import CORSMiddleware

from core.security import SecurityHeaders
from core.config_secure import Settings


def test_security_headers_applied():
    """Test that security headers are correctly applied to responses."""
    app = FastAPI()
    
    # Add CORS first (as in main.py)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Add security headers middleware
    app.add_middleware(SecurityHeaders)
    
    @app.get("/test")
    async def test_endpoint():
        return {"message": "test"}
    
    client = TestClient(app)
    response = client.get("/test")
    
    # Check required security headers
    assert response.headers.get("X-Content-Type-Options") == "nosniff"
    assert response.headers.get("X-Frame-Options") == "DENY"
    assert response.headers.get("X-XSS-Protection") == "1; mode=block"
    assert response.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert response.headers.get("Permissions-Policy") == "geolocation=(), microphone=(), camera=()"
    assert "Content-Security-Policy" in response.headers
    
    # Additional security headers
    assert response.headers.get("X-Permitted-Cross-Domain-Policies") == "none"
    assert response.headers.get("X-Download-Options") == "noopen"
    assert response.headers.get("X-DNS-Prefetch-Control") == "off"


def test_hsts_header_in_production():
    """Test that HSTS header is applied in production environment."""
    settings = Settings(ENVIRONMENT="production")
    app = FastAPI()
    
    # Add security headers middleware with production settings
    app.add_middleware(SecurityHeaders, settings=settings)
    
    @app.get("/test")
    async def test_endpoint():
        return {"message": "test"}
    
    client = TestClient(app)
    response = client.get("/test")
    
    # Check HSTS header
    assert response.headers.get("Strict-Transport-Security") == "max-age=31536000; includeSubDomains"


def test_csp_development_vs_production():
    """Test different CSP policies for development and production."""
    # Development
    dev_settings = Settings(ENVIRONMENT="development")
    dev_app = FastAPI()
    dev_app.add_middleware(SecurityHeaders, settings=dev_settings)
    
    @dev_app.get("/test")
    async def test_endpoint():
        return {"message": "test"}
    
    dev_client = TestClient(dev_app)
    dev_response = dev_client.get("/test")
    dev_csp = dev_response.headers.get("Content-Security-Policy", "")
    
    # Development should have more permissive CSP
    assert "script-src 'self' 'unsafe-inline' 'unsafe-eval' *" in dev_csp
    
    # Production
    prod_settings = Settings(ENVIRONMENT="production")
    prod_app = FastAPI()
    prod_app.add_middleware(SecurityHeaders, settings=prod_settings)
    
    @prod_app.get("/test")
    async def test_endpoint_prod():
        return {"message": "test"}
    
    prod_client = TestClient(prod_app)
    prod_response = prod_client.get("/test")
    prod_csp = prod_response.headers.get("Content-Security-Policy", "")
    
    # Production should have stricter CSP
    assert "upgrade-insecure-requests" in prod_csp
    assert "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.jsdelivr.net" in prod_csp


def test_server_header_removed():
    """Test that server header is removed if present."""
    app = FastAPI()
    app.add_middleware(SecurityHeaders)
    
    @app.get("/test")
    async def test_endpoint():
        return {"message": "test"}
    
    client = TestClient(app)
    response = client.get("/test")
    
    # Server header should not be present
    assert "server" not in response.headers


if __name__ == "__main__":
    test_security_headers_applied()
    test_hsts_header_in_production()
    test_csp_development_vs_production()
    test_server_header_removed()
    print("All security header tests passed!")