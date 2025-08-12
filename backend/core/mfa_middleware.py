"""
MFA Middleware
Enforces multi-factor authentication on protected routes
"""

from typing import Optional, Callable
from datetime import datetime, timedelta
from fastapi import Request, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import jwt

from core.config import settings
from core.database import get_db
from models import User


class MFAMiddleware:
    """Middleware to enforce MFA on protected routes."""
    
    def __init__(
        self,
        require_mfa: bool = True,
        mfa_check_interval_minutes: int = 30
    ):
        self.require_mfa = require_mfa
        self.mfa_check_interval = timedelta(minutes=mfa_check_interval_minutes)
        self.security = HTTPBearer()
    
    async def __call__(
        self,
        request: Request,
        call_next: Callable
    ):
        """Check MFA status for authenticated users."""
        
        # Skip MFA check for public endpoints
        public_paths = [
            "/api/v1/auth/login",
            "/api/v1/auth/register",
            "/api/v1/auth/forgot-password",
            "/api/v1/mfa/verify",  # Allow MFA verification
            "/api/v1/mfa/send-code",  # Allow sending codes
            "/health",
            "/docs",
            "/redoc",
            "/openapi.json"
        ]
        
        if any(request.url.path.startswith(path) for path in public_paths):
            return await call_next(request)
        
        # Get authorization header
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            # Let the auth middleware handle this
            return await call_next(request)
        
        # Decode token to get user ID
        token = auth_header.split(" ")[1]
        try:
            payload = jwt.decode(
                token,
                settings.SECRET_KEY,
                algorithms=["HS256"]
            )
            user_id = payload.get("sub")
        except jwt.JWTError:
            # Let the auth middleware handle this
            return await call_next(request)
        
        # Get user from database
        async for db in get_db():
            result = await db.execute(
                select(User).where(User.id == user_id)
            )
            user = result.scalar_one_or_none()
            
            if not user:
                return await call_next(request)
            
            # Check if MFA is required
            if self.require_mfa and user.mfa_enabled:
                # Check if MFA was recently verified
                if user.last_mfa_verified:
                    time_since_mfa = datetime.utcnow() - user.last_mfa_verified
                    if time_since_mfa > self.mfa_check_interval:
                        # MFA verification expired
                        raise HTTPException(
                            status_code=status.HTTP_403_FORBIDDEN,
                            detail={
                                "error": "MFA verification required",
                                "code": "MFA_REQUIRED",
                                "last_verified": user.last_mfa_verified.isoformat()
                            }
                        )
                else:
                    # MFA enabled but never verified in this session
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail={
                            "error": "MFA verification required",
                            "code": "MFA_REQUIRED",
                            "mfa_configured": True
                        }
                    )
            
            # Store user in request state for downstream use
            request.state.user = user
            break
        
        # Continue to the endpoint
        response = await call_next(request)
        return response


def require_mfa(
    mfa_check_interval_minutes: int = 30
) -> Callable:
    """Decorator to require MFA for specific endpoints."""
    
    def decorator(func: Callable) -> Callable:
        async def wrapper(request: Request, *args, **kwargs):
            # Check if user has MFA enabled and verified
            user = getattr(request.state, "user", None)
            
            if user and user.mfa_enabled:
                if not user.last_mfa_verified:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail={
                            "error": "MFA verification required",
                            "code": "MFA_REQUIRED"
                        }
                    )
                
                time_since_mfa = datetime.utcnow() - user.last_mfa_verified
                if time_since_mfa > timedelta(minutes=mfa_check_interval_minutes):
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail={
                            "error": "MFA verification expired",
                            "code": "MFA_EXPIRED",
                            "last_verified": user.last_mfa_verified.isoformat()
                        }
                    )
            
            return await func(request, *args, **kwargs)
        
        return wrapper
    
    return decorator


# High-security endpoints that always require recent MFA
HIGH_SECURITY_ENDPOINTS = [
    "/api/v1/billing",  # Payment operations
    "/api/v1/integrations/api-keys",  # API key management
    "/api/v1/workspaces/*/delete",  # Workspace deletion
    "/api/v1/auth/change-password",  # Password changes
    "/api/v1/mfa/disable-all",  # Disable all MFA
    "/api/v1/white-label/domain",  # Domain configuration
]


def is_high_security_endpoint(path: str) -> bool:
    """Check if endpoint requires elevated security."""
    for pattern in HIGH_SECURITY_ENDPOINTS:
        if "*" in pattern:
            # Simple wildcard matching
            pattern_parts = pattern.split("*")
            if len(pattern_parts) == 2:
                if path.startswith(pattern_parts[0]) and path.endswith(pattern_parts[1]):
                    return True
        elif path.startswith(pattern):
            return True
    
    return False