"""RBAC (Role-Based Access Control) system for OWASP A01 compliance.

Provides secure role checking and permission management.
"""

from datetime import datetime
from enum import Enum
from functools import wraps
from typing import Any, List, Optional, Set
from uuid import uuid4

from fastapi import HTTPException, status
from pydantic import BaseModel
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    String,
    Table,
    insert,
    select,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import relationship

from core.database import Base


class Role(str, Enum):
    """System roles with hierarchical permissions."""

    ADMIN = "admin"
    USER = "user"
    GUEST = "guest"


class Permission(str, Enum):
    """System permissions."""

    # User management
    CREATE_USER = "create_user"
    READ_USER = "read_user"
    UPDATE_USER = "update_user"
    DELETE_USER = "delete_user"

    # Campaign management
    CREATE_CAMPAIGN = "create_campaign"
    READ_CAMPAIGN = "read_campaign"
    UPDATE_CAMPAIGN = "update_campaign"
    DELETE_CAMPAIGN = "delete_campaign"

    # Analytics
    READ_ANALYTICS = "read_analytics"
    EXPORT_DATA = "export_data"

    # System administration
    MANAGE_SYSTEM = "manage_system"
    VIEW_AUDIT_LOGS = "view_audit_logs"


# Role-permission mapping with hierarchical access
ROLE_PERMISSIONS = {
    Role.ADMIN: [
        # Full access to everything
        Permission.CREATE_USER,
        Permission.READ_USER,
        Permission.UPDATE_USER,
        Permission.DELETE_USER,
        Permission.CREATE_CAMPAIGN,
        Permission.READ_CAMPAIGN,
        Permission.UPDATE_CAMPAIGN,
        Permission.DELETE_CAMPAIGN,
        Permission.READ_ANALYTICS,
        Permission.EXPORT_DATA,
        Permission.MANAGE_SYSTEM,
        Permission.VIEW_AUDIT_LOGS,
    ],
    Role.USER: [
        # Standard user permissions
        Permission.READ_USER,
        Permission.CREATE_CAMPAIGN,
        Permission.READ_CAMPAIGN,
        Permission.UPDATE_CAMPAIGN,
        Permission.DELETE_CAMPAIGN,
        Permission.READ_ANALYTICS,
    ],
    Role.GUEST: [
        # Read-only access
        Permission.READ_CAMPAIGN,
        Permission.READ_ANALYTICS,
    ],
}


# Association table for user-role many-to-many relationship
user_roles = Table(
    "user_roles",
    Base.metadata,
    Column("user_id", UUID(as_uuid=True), ForeignKey("users.id"), primary_key=True),
    Column(
        "role_id",
        UUID(as_uuid=True),
        ForeignKey("rbac_roles.id"),
        primary_key=True,
    ),
    Column("assigned_at", DateTime, default=datetime.utcnow),
    Column("assigned_by", UUID(as_uuid=True), ForeignKey("users.id")),
)


class RBACRole(Base):
    """Role model for RBAC system."""

    __tablename__ = "rbac_roles"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    name = Column(String(50), unique=True, nullable=False, index=True)
    description = Column(String(255))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationship to users
    users = relationship("User", secondary=user_roles, back_populates="roles")


class UserRole(BaseModel):
    """Pydantic model for user role."""

    role: Role
    assigned_at: datetime


class RBACService:
    """Service for role-based access control operations."""

    @staticmethod
    def get_user_permissions(user_roles: list[Role]) -> List[Permission]:
        """Get all permissions for user based on their roles."""
        permissions = set()
        for role in user_roles:
            permissions.update(ROLE_PERMISSIONS.get(role, []))
        return list(permissions)

    @staticmethod
    def has_permission(user_roles: list[Role], required_permission: Permission) -> bool:
        """Check if user has required permission based on roles."""
        user_permissions = RBACService.get_user_permissions(user_roles)
        return required_permission in user_permissions

    @staticmethod
    def has_role(user_roles: list[Role], required_role: Role) -> bool:
        """Check if user has specific role."""
        return required_role in user_roles

    @staticmethod
    def is_admin(user_roles: list[Role]) -> bool:
        """Check if user has admin role."""
        return Role.ADMIN in user_roles

    @staticmethod
    def get_effective_role(user_roles: list[Role]) -> Role:
        """Get the highest privilege role for the user."""
        if Role.ADMIN in user_roles:
            return Role.ADMIN
        elif Role.USER in user_roles:
            return Role.USER
        else:
            return Role.GUEST

    @staticmethod
    def validate_role_hierarchy(assigner_roles: list[Role], target_role: Role) -> bool:
        """Validate that user can assign/modify the target role."""
        # Only admins can assign roles
        if Role.ADMIN not in assigner_roles:
            return False

        # Admins can assign any role
        return True


def require_permission(permission: Permission):
    """Decorator to require specific permission for endpoint access."""

    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Extract current_user from kwargs (FastAPI dependency)
            current_user = kwargs.get("current_user")
            if not current_user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Authentication required",
                )

            # Get user roles (from JWT token or database)
            user_roles = getattr(current_user, "roles", [Role.GUEST])
            if isinstance(user_roles, str):
                user_roles = [Role(user_roles)]
            elif not isinstance(user_roles, list):
                user_roles = [Role.GUEST]

            # Check permission
            if not RBACService.has_permission(user_roles, permission):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Insufficient permissions. Required: {permission.value}",
                )

            return await func(*args, **kwargs)

        return wrapper

    return decorator


def require_role(role: Role):
    """Decorator to require specific role for endpoint access."""

    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Extract current_user from kwargs (FastAPI dependency)
            current_user = kwargs.get("current_user")
            if not current_user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Authentication required",
                )

            # Get user roles
            user_roles = getattr(current_user, "roles", [Role.GUEST])
            if isinstance(user_roles, str):
                user_roles = [Role(user_roles)]
            elif not isinstance(user_roles, list):
                user_roles = [Role.GUEST]

            # Check role
            if not RBACService.has_role(user_roles, role):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Insufficient role. Required: {role.value}",
                )

            return await func(*args, **kwargs)

        return wrapper

    return decorator


def admin_required(func):
    """Decorator to require admin role for endpoint access."""
    return require_role(Role.ADMIN)(func)


def authenticated_required(func):
    """Decorator to require any authenticated user (non-guest)."""

    @wraps(func)
    async def wrapper(*args, **kwargs):
        current_user = kwargs.get("current_user")
        if not current_user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required",
            )

        user_roles = getattr(current_user, "roles", [Role.GUEST])
        if isinstance(user_roles, str):
            user_roles = [Role(user_roles)]
        elif not isinstance(user_roles, list):
            user_roles = [Role.GUEST]

        effective_role = RBACService.get_effective_role(user_roles)
        if effective_role == Role.GUEST:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Authenticated user required",
            )

        return await func(*args, **kwargs)

    return wrapper


class RBACMiddleware:
    """Middleware for RBAC enforcement."""

    def __init__(self, app):
        """Initialize middleware with app."""
        self.app = app

    async def __call__(self, scope, receive, send):
        """Call middleware."""
        # Add RBAC context to request if needed
        return await self.app(scope, receive, send)


# Utility functions for JWT token enhancement
def add_roles_to_token(user_roles: list[Role]) -> dict:
    """Add roles to JWT token payload."""
    return {
        "roles": [role.value for role in user_roles],
        "permissions": [
            perm.value for perm in RBACService.get_user_permissions(user_roles)
        ],
    }


def extract_roles_from_token(payload: dict) -> list[Role]:
    """Extract roles from JWT token payload."""
    roles_data = payload.get("roles", [])
    try:
        return [Role(role) for role in roles_data]
    except (ValueError, TypeError):
        return [Role.GUEST]


async def get_user_roles(user_id: str, db: AsyncSession) -> list[Role]:
    """Get user roles from database."""
    from models.user import User

    # Query user with roles
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        return [Role.GUEST]

    # If user has roles relationship, extract them
    if hasattr(user, "roles") and user.roles:
        return [Role(role.name) for role in user.roles if role.is_active]

    # Default to USER role for authenticated users, GUEST for others
    return [Role.USER] if user.is_active else [Role.GUEST]


async def assign_role_to_user(
    user_id: str,
    role: Role,
    assigned_by_id: str,
    db: AsyncSession,
) -> bool:
    """Assign role to user with proper validation."""
    # Validate assigner permissions
    assigner_roles = await get_user_roles(assigned_by_id, db)
    if not RBACService.validate_role_hierarchy(assigner_roles, role):
        return False

    # Check if role exists
    role_result = await db.execute(select(RBACRole).where(RBACRole.name == role.value))
    role_obj = role_result.scalar_one_or_none()

    if not role_obj:
        # Create role if it doesn't exist
        role_obj = RBACRole(
            name=role.value,
            description=f"System role: {role.value}",
            is_active=True,
        )
        db.add(role_obj)
        await db.flush()

    # Assign role to user
    await db.execute(
        insert(user_roles).values(
            user_id=user_id,
            role_id=role_obj.id,
            assigned_by=assigned_by_id,
        ),
    )

    await db.commit()
    return True
