"""Session middleware for secure cookie handling and CSRF protection."""

import secrets
from typing import Optional

from fastapi import HTTPException, Request, Response, status
from starlette.middleware.base import BaseHTTPMiddleware

from .config import settings
from .session_manager import SessionData, session_manager


class SessionMiddleware(BaseHTTPMiddleware):
    """Middleware for secure session management with cookies and CSRF protection."""

    def __init__(self, app, session_cookie_name: str = "hodos_session"):
        super().__init__(app)
        self.session_cookie_name = session_cookie_name
        
    async def dispatch(self, request: Request, call_next):
        """Process request with session handling."""
        # Extract session from cookie
        session_id = request.cookies.get(self.session_cookie_name)
        session_data = None
        
        if session_id:
            # Get client info
            ip_address = self._get_client_ip(request)
            user_agent = request.headers.get("user-agent", "")
            
            # Validate and refresh session
            session_data = await session_manager.refresh_session(
                session_id, ip_address, user_agent
            )
        
        # Add session to request state
        request.state.session_id = session_id
        request.state.session_data = session_data
        
        # Process request
        response = await call_next(request)
        
        # Handle session cookies in response
        if hasattr(request.state, "new_session_id"):
            # New session created during request
            self._set_session_cookie(
                response,
                request.state.new_session_id,
                request.state.new_session_data
            )
        elif hasattr(request.state, "destroy_session") and request.state.destroy_session:
            # Session destroyed during request
            self._destroy_session_cookie(response)
        
        return response
    
    def _get_client_ip(self, request: Request) -> str:
        """Extract client IP address with proxy support."""
        # Check for forwarded headers (when behind proxy/load balancer)
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            # Take the first IP (original client)
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip
        
        # Fallback to direct client IP
        return request.client.host if request.client else "unknown"
    
    def _set_session_cookie(
        self,
        response: Response,
        session_id: str,
        session_data: SessionData
    ) -> None:
        """Set secure session cookie."""
        response.set_cookie(
            key=self.session_cookie_name,
            value=session_id,
            max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            httponly=settings.SESSION_COOKIE_HTTPONLY,
            secure=settings.SESSION_COOKIE_SECURE,
            samesite=settings.SESSION_COOKIE_SAMESITE,
            domain=None,  # Let browser determine
            path="/"
        )
    
    def _destroy_session_cookie(self, response: Response) -> None:
        """Remove session cookie."""
        response.delete_cookie(
            key=self.session_cookie_name,
            httponly=settings.SESSION_COOKIE_HTTPONLY,
            secure=settings.SESSION_COOKIE_SECURE,
            samesite=settings.SESSION_COOKIE_SAMESITE,
            path="/"
        )


class CSRFProtection:
    """CSRF token generation and validation."""
    
    @staticmethod
    def generate_csrf_token() -> str:
        """Generate CSRF token."""
        return secrets.token_urlsafe(32)
    
    @staticmethod
    def validate_csrf_token(
        request: Request,
        provided_token: Optional[str] = None
    ) -> bool:
        """Validate CSRF token from session and request."""
        session_data = getattr(request.state, "session_data", None)
        if not session_data:
            return False
        
        expected_token = session_data.csrf_token
        
        # Get token from header or form data
        if not provided_token:
            provided_token = request.headers.get("x-csrf-token")
        
        if not provided_token:
            # Try to get from form data (for POST requests)
            if hasattr(request, "form"):
                form = getattr(request, "_form", None)
                if form:
                    provided_token = form.get("csrf_token")
        
        return provided_token and secrets.compare_digest(expected_token, provided_token)


def require_csrf_token(request: Request) -> None:
    """Decorator/function to require CSRF token validation."""
    if not CSRFProtection.validate_csrf_token(request):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid or missing CSRF token"
        )


def get_current_session(request: Request) -> Optional[SessionData]:
    """Get current session data from request."""
    return getattr(request.state, "session_data", None)


def require_session(request: Request) -> SessionData:
    """Require valid session or raise 401."""
    session_data = get_current_session(request)
    if not session_data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Valid session required"
        )
    return session_data


async def create_session_for_user(
    request: Request,
    response: Response,
    user_id: str,
    email: str,
    roles: list[str]
) -> tuple[str, SessionData]:
    """Create new session for user and set cookie."""
    ip_address = SessionMiddleware(None)._get_client_ip(request)
    user_agent = request.headers.get("user-agent", "")
    
    session_id, session_data = await session_manager.create_session(
        user_id=user_id,
        email=email,
        roles=roles,
        ip_address=ip_address,
        user_agent=user_agent
    )
    
    # Set session cookie
    response.set_cookie(
        key="hodos_session",
        value=session_id,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        httponly=settings.SESSION_COOKIE_HTTPONLY,
        secure=settings.SESSION_COOKIE_SECURE,
        samesite=settings.SESSION_COOKIE_SAMESITE,
        path="/"
    )
    
    return session_id, session_data


async def destroy_session(request: Request, response: Response) -> bool:
    """Destroy current session."""
    session_id = getattr(request.state, "session_id", None)
    if not session_id:
        return False
    
    # Invalidate session in Redis
    success = await session_manager.invalidate_session(session_id)
    
    # Remove cookie
    response.delete_cookie(
        key="hodos_session",
        httponly=settings.SESSION_COOKIE_HTTPONLY,
        secure=settings.SESSION_COOKIE_SECURE,
        samesite=settings.SESSION_COOKIE_SAMESITE,
        path="/"
    )
    
    return success