"""API key management endpoints."""

from typing import Optional

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel

from core.api_gateway import api_key_manager
from core.session_middleware import require_session

router = APIRouter()


class CreateAPIKeyRequest(BaseModel):
    """Request model for creating API key."""

    name: str
    permissions: Optional[list[str]] = None
    rate_limit_per_minute: int = 1000
    expires_in_days: Optional[int] = None


class APIKeyResponse(BaseModel):
    """API key response model."""

    key_id: str
    name: str
    api_key: str | None = None  # Only returned on creation
    permissions: list[str]
    rate_limit_per_minute: int
    is_active: bool
    created_at: str
    last_used: str | None = None
    expires_at: Optional[str] = None


class APIKeyListResponse(BaseModel):
    """API key list response."""

    api_keys: list[APIKeyResponse]
    total: int


@router.post("/create", response_model=APIKeyResponse)
async def create_api_key(
    request: Request,
    create_request: CreateAPIKeyRequest,
):
    """Create new API key for current user."""
    session_data = require_session(request)

    # Validate permissions
    if create_request.permissions:
        allowed_permissions = [
            "read",
            "write",
            "admin",
            "campaigns",
            "analytics",
            "integrations",
        ]
        invalid_permissions = [
            p for p in create_request.permissions if p not in allowed_permissions
        ]
        if invalid_permissions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid permissions: {invalid_permissions}",
            )

    # Create API key
    api_key, api_key_data = await api_key_manager.create_api_key(
        user_id=session_data.user_id,
        name=create_request.name,
        permissions=create_request.permissions,
        rate_limit_per_minute=create_request.rate_limit_per_minute,
        expires_in_days=create_request.expires_in_days,
    )

    return APIKeyResponse(
        key_id=api_key_data.key_id,
        name=api_key_data.name,
        api_key=api_key,  # Only return the key on creation
        permissions=api_key_data.permissions,
        rate_limit_per_minute=api_key_data.rate_limit_per_minute,
        is_active=api_key_data.is_active,
        created_at=api_key_data.created_at.isoformat(),
        last_used=api_key_data.last_used.isoformat()
        if api_key_data.last_used
        else None,
        expires_at=api_key_data.expires_at.isoformat()
        if api_key_data.expires_at
        else None,
    )


@router.get("/list", response_model=APIKeyListResponse)
async def list_api_keys(request: Request):
    """List all API keys for current user."""
    session_data = require_session(request)

    api_keys = await api_key_manager.list_user_api_keys(session_data.user_id)

    return APIKeyListResponse(
        api_keys=[
            APIKeyResponse(
                key_id=key.key_id,
                name=key.name,
                permissions=key.permissions,
                rate_limit_per_minute=key.rate_limit_per_minute,
                is_active=key.is_active,
                created_at=key.created_at.isoformat(),
                last_used=key.last_used.isoformat() if key.last_used else None,
                expires_at=key.expires_at.isoformat() if key.expires_at else None,
            )
            for key in api_keys
        ],
        total=len(api_keys),
    )


@router.delete("/revoke/{key_id}")
async def revoke_api_key(request: Request, key_id: str):
    """Revoke API key."""
    session_data = require_session(request)

    success = await api_key_manager.revoke_api_key(key_id, session_data.user_id)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found or not owned by user",
        )

    return {"success": True, "message": "API key revoked successfully"}


@router.get("/usage-stats")
async def get_api_usage_stats(request: Request, days: int = 7):
    """Get API usage statistics."""
    session_data = require_session(request)

    # Only allow admin users to see global stats
    if "admin" not in session_data.roles:
        # Regular users can only see limited stats for their keys
        api_keys = await api_key_manager.list_user_api_keys(session_data.user_id)
        return {
            "user_id": session_data.user_id,
            "api_keys_count": len(api_keys),
            "active_keys": len([k for k in api_keys if k.is_active]),
        }

    # Admin users get full stats
    stats = await api_key_manager.get_api_usage_stats(days)
    return stats
