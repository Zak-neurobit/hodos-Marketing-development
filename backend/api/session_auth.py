"""Enhanced authentication endpoints with secure session management."""

from typing import Optional

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
    Response,
    status,
)
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.auth import get_password_hash, verify_password
from core.config import settings
from core.database import get_db
from core.session_manager import session_manager
from core.session_middleware import (
    create_session_for_user,
    destroy_session,
    get_current_session,
    require_csrf_token,
    require_session,
)
from models import User

router = APIRouter()


class SessionLoginResponse(BaseModel):
    """Response for session-based login."""

    success: bool
    message: str
    csrf_token: str
    user: dict
    session_expires_in: int


class UserCreate(BaseModel):
    """User creation model."""

    email: EmailStr
    password: str
    full_name: Optional[str] = None


class UserResponse(BaseModel):
    """User response model."""

    id: str
    email: str
    full_name: Optional[str] = None
    is_active: bool


class SessionInfo(BaseModel):
    """Session information model."""

    session_id: str
    user_id: str
    email: str
    roles: list[str]
    created_at: str
    last_activity: str
    ip_address: str
    csrf_token: str
    expires_in_minutes: int


@router.post("/login", response_model=SessionLoginResponse)
async def session_login(
    request: Request,
    response: Response,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
):
    """Login with session-based authentication."""
    # Find user
    result = await db.execute(select(User).where(User.email == form_data.username))
    user = result.scalar_one_or_none()

    if not user or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is disabled",
        )

    # Create secure session
    session_id, session_data = await create_session_for_user(
        request=request,
        response=response,
        user_id=str(user.id),
        email=user.email,
        roles=[],  # TODO: Get user roles from database
    )

    return SessionLoginResponse(
        success=True,
        message="Login successful",
        csrf_token=session_data.csrf_token,
        user={
            "id": str(user.id),
            "email": user.email,
            "full_name": user.full_name,
            "is_active": user.is_active,
        },
        session_expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
    )


@router.post("/register", response_model=UserResponse)
async def register(
    request: Request,
    user_create: UserCreate,
    db: AsyncSession = Depends(get_db),
):
    """Register new user account."""
    # Check if user exists
    result = await db.execute(select(User).where(User.email == user_create.email))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    # Validate password strength
    if len(user_create.password) < settings.PASSWORD_MIN_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Password must be at least {settings.PASSWORD_MIN_LENGTH} characters",
        )

    # Create new user
    user = User(
        email=user_create.email,
        password_hash=get_password_hash(user_create.password),
        full_name=user_create.full_name,
        is_active=True,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    return UserResponse(
        id=str(user.id),
        email=user.email,
        full_name=user.full_name,
        is_active=user.is_active,
    )


@router.post("/logout")
async def logout(request: Request, response: Response):
    """Logout and destroy session."""
    success = await destroy_session(request, response)

    return {
        "success": success,
        "message": "Logout successful" if success else "No active session",
    }


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Get current user information from session."""
    session_data = require_session(request)

    # Get user from database
    result = await db.execute(select(User).where(User.id == session_data.user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    return UserResponse(
        id=str(user.id),
        email=user.email,
        full_name=user.full_name,
        is_active=user.is_active,
    )


@router.get("/session-info", response_model=SessionInfo)
async def get_session_info(request: Request):
    """Get current session information."""
    session_data = require_session(request)
    session_id = getattr(request.state, "session_id", "")

    return SessionInfo(
        session_id=session_id,
        user_id=session_data.user_id,
        email=session_data.email,
        roles=session_data.roles,
        created_at=session_data.created_at.isoformat(),
        last_activity=session_data.last_activity.isoformat(),
        ip_address=session_data.ip_address,
        csrf_token=session_data.csrf_token,
        expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
    )


@router.post("/refresh-session")
async def refresh_session(request: Request):
    """Refresh current session."""
    session_data = get_current_session(request)
    if not session_data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No active session",
        )

    # Session is automatically refreshed by middleware
    return {
        "success": True,
        "message": "Session refreshed",
        "expires_in_minutes": settings.ACCESS_TOKEN_EXPIRE_MINUTES,
    }


@router.get("/sessions")
async def list_user_sessions(request: Request):
    """List all active sessions for current user."""
    session_data = require_session(request)

    sessions = await session_manager.get_user_sessions(session_data.user_id)

    return {
        "sessions": [
            {
                "created_at": session.created_at.isoformat(),
                "last_activity": session.last_activity.isoformat(),
                "ip_address": session.ip_address,
                "user_agent": session.user_agent[:100] + "..."
                if len(session.user_agent) > 100
                else session.user_agent,
                "is_current": session.session_fingerprint
                == session_data.session_fingerprint,
            }
            for session in sessions
        ],
        "total": len(sessions),
    }


@router.post("/logout-all")
async def logout_all_sessions(
    request: Request,
    response: Response,
):
    """Logout from all sessions except current one."""
    session_data = require_session(request)
    session_id = getattr(request.state, "session_id", None)

    count = await session_manager.invalidate_user_sessions(
        session_data.user_id,
        except_session=session_id,
    )

    return {"success": True, "message": f"Logged out from {count} other sessions"}


@router.get("/csrf-token")
async def get_csrf_token(request: Request):
    """Get CSRF token for current session."""
    session_data = require_session(request)

    return {"csrf_token": session_data.csrf_token}


@router.post("/validate-csrf")
async def validate_csrf_token(request: Request):
    """Validate CSRF token (example protected endpoint)."""
    require_csrf_token(request)

    return {"success": True, "message": "CSRF token is valid"}


# Protected endpoint example with CSRF
@router.post("/protected-action")
async def protected_action(request: Request):
    """Example of protected action requiring CSRF token."""
    # Require valid session
    session_data = require_session(request)

    # Require CSRF token for state-changing operations
    require_csrf_token(request)

    return {
        "success": True,
        "message": "Protected action completed",
        "user_id": session_data.user_id,
    }


@router.get("/session-stats")
async def get_session_stats(request: Request):
    """Get session statistics (admin/debug endpoint)."""
    session_data = require_session(request)

    # Only allow for admin users (this is a simple check, expand as needed)
    if "admin" not in session_data.roles:
        user_stats = await session_manager.get_session_stats(session_data.user_id)
        return user_stats

    # Admin can see global stats
    global_stats = await session_manager.get_session_stats()
    return global_stats
