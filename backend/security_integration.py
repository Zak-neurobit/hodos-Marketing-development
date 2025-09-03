"""Integration module for adding secure session management and API gateway to FastAPI app."""

from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI

from api import api_keys, session_auth
from core.api_gateway import APIGatewayMiddleware
from core.session_cleanup import session_cleanup_service
from core.session_middleware import SessionMiddleware


class SecurityIntegration:
    """Integration class for adding security features to FastAPI app."""
    
    def __init__(self, app: FastAPI):
        self.app = app
        self.cleanup_service_started = False
    
    def integrate_security(self) -> None:
        """Add all security features to the FastAPI app."""
        
        # 1. Add middleware (order matters!)
        self.app.add_middleware(APIGatewayMiddleware)
        self.app.add_middleware(SessionMiddleware)
        
        # 2. Add security-related routes
        self.app.include_router(
            session_auth.router,
            prefix="/api/v1/auth",
            tags=["Authentication"]
        )
        
        self.app.include_router(
            api_keys.router,
            prefix="/api/v1/api-keys",
            tags=["API Keys"]
        )
        
        # 3. Add startup and shutdown handlers
        self._add_lifecycle_handlers()
        
        print("✅ Security integration complete!")
        print("🛡️  Features enabled:")
        print("   - Redis-based session management")
        print("   - Secure HTTP-only cookies")
        print("   - CSRF protection")
        print("   - Session fixation protection")
        print("   - Concurrent session limiting")
        print("   - API gateway with rate limiting")
        print("   - API key management")
        print("   - Request signing for sensitive endpoints")
        print("   - Security headers")
        print("   - Session activity tracking")
        print("   - Automated session cleanup")
    
    def _add_lifecycle_handlers(self) -> None:
        """Add startup and shutdown handlers for security services."""
        
        @asynccontextmanager
        async def lifespan(app: FastAPI):
            """Application lifespan manager."""
            # Startup
            await self._startup()
            yield
            # Shutdown  
            await self._shutdown()
        
        # Replace the app's lifespan if it doesn't have one
        if not hasattr(self.app.router, "lifespan_context"):
            self.app.router.lifespan_context = lifespan
    
    async def _startup(self) -> None:
        """Startup tasks for security services."""
        print("🚀 Starting security services...")
        
        # Start session cleanup service
        await session_cleanup_service.start()
        self.cleanup_service_started = True
        
        print("✅ Security services started")
    
    async def _shutdown(self) -> None:
        """Shutdown tasks for security services."""
        print("🛑 Stopping security services...")
        
        # Stop cleanup service if running
        if self.cleanup_service_started:
            await session_cleanup_service.stop()
        
        print("✅ Security services stopped")


def add_security_to_app(app: FastAPI) -> SecurityIntegration:
    """Helper function to add security to FastAPI app."""
    integration = SecurityIntegration(app)
    integration.integrate_security()
    return integration


# Example usage in main.py:
"""
from fastapi import FastAPI
from security_integration import add_security_to_app

app = FastAPI(
    title="HODOS Marketing Platform",
    description="AI-powered marketing automation platform with enterprise security",
    version="1.0.0"
)

# Add security features
security = add_security_to_app(app)

# Your other routes and middleware...
"""

# Security configuration validation
def validate_security_config() -> None:
    """Validate security configuration on startup."""
    from core.config import settings
    
    issues = []
    
    # Check Redis configuration
    if not settings.REDIS_URL:
        issues.append("REDIS_URL must be configured for session management")
    
    # Check security settings
    if not settings.SECRET_KEY:
        issues.append("SECRET_KEY must be set for secure sessions")
    
    if len(settings.SECRET_KEY) < 32:
        issues.append("SECRET_KEY should be at least 32 characters long")
    
    # Check session cookie settings
    if settings.ENVIRONMENT == "production":
        if not settings.SESSION_COOKIE_SECURE:
            issues.append("SESSION_COOKIE_SECURE should be True in production")
        
        if not settings.SESSION_COOKIE_HTTPONLY:
            issues.append("SESSION_COOKIE_HTTPONLY should be True")
    
    # Check rate limiting
    if not settings.RATE_LIMIT_ENABLED:
        print("⚠️  Rate limiting is disabled")
    
    if issues:
        print("❌ Security configuration issues:")
        for issue in issues:
            print(f"   - {issue}")
        raise ValueError("Security configuration is invalid")
    
    print("✅ Security configuration validated")


if __name__ == "__main__":
    """Validate configuration when run directly."""
    validate_security_config()
    print("🔒 HODOS Marketing Security Integration Ready!")