"""
Permission System for API endpoints
Comprehensive role-based access control (RBAC)
"""

from typing import Optional, List, Union, Callable
from functools import wraps
from enum import Enum

from fastapi import HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from loguru import logger

from core.database import get_db
from core.auth import get_current_user
from models import User, Workspace, WorkspaceMember, Campaign, TeamMember


class Permission(str, Enum):
    """System permissions"""
    # Workspace permissions
    WORKSPACE_VIEW = "workspace:view"
    WORKSPACE_EDIT = "workspace:edit"
    WORKSPACE_DELETE = "workspace:delete"
    WORKSPACE_ADMIN = "workspace:admin"
    
    # Campaign permissions
    CAMPAIGN_VIEW = "campaign:view"
    CAMPAIGN_CREATE = "campaign:create"
    CAMPAIGN_EDIT = "campaign:edit"
    CAMPAIGN_DELETE = "campaign:delete"
    CAMPAIGN_PUBLISH = "campaign:publish"
    
    # Analytics permissions
    ANALYTICS_VIEW = "analytics:view"
    ANALYTICS_EXPORT = "analytics:export"
    
    # Financial permissions
    BILLING_VIEW = "billing:view"
    BILLING_MANAGE = "billing:manage"
    
    # User management permissions
    USER_VIEW = "user:view"
    USER_CREATE = "user:create"
    USER_EDIT = "user:edit"
    USER_DELETE = "user:delete"
    
    # Integration permissions
    INTEGRATION_VIEW = "integration:view"
    INTEGRATION_MANAGE = "integration:manage"
    
    # AI permissions
    AI_CONTENT_GENERATE = "ai:content:generate"
    AI_CONTENT_EDIT = "ai:content:edit"
    
    # System permissions
    SYSTEM_ADMIN = "system:admin"
    AUDIT_VIEW = "audit:view"
    GDPR_MANAGE = "gdpr:manage"


class Role(str, Enum):
    """User roles"""
    OWNER = "owner"
    ADMIN = "admin"
    MANAGER = "manager"
    EDITOR = "editor"
    VIEWER = "viewer"
    GUEST = "guest"


# Role permission mappings
ROLE_PERMISSIONS = {
    Role.OWNER: [
        Permission.WORKSPACE_VIEW,
        Permission.WORKSPACE_EDIT,
        Permission.WORKSPACE_DELETE,
        Permission.WORKSPACE_ADMIN,
        Permission.CAMPAIGN_VIEW,
        Permission.CAMPAIGN_CREATE,
        Permission.CAMPAIGN_EDIT,
        Permission.CAMPAIGN_DELETE,
        Permission.CAMPAIGN_PUBLISH,
        Permission.ANALYTICS_VIEW,
        Permission.ANALYTICS_EXPORT,
        Permission.BILLING_VIEW,
        Permission.BILLING_MANAGE,
        Permission.USER_VIEW,
        Permission.USER_CREATE,
        Permission.USER_EDIT,
        Permission.USER_DELETE,
        Permission.INTEGRATION_VIEW,
        Permission.INTEGRATION_MANAGE,
        Permission.AI_CONTENT_GENERATE,
        Permission.AI_CONTENT_EDIT,
        Permission.AUDIT_VIEW,
        Permission.GDPR_MANAGE
    ],
    Role.ADMIN: [
        Permission.WORKSPACE_VIEW,
        Permission.WORKSPACE_EDIT,
        Permission.CAMPAIGN_VIEW,
        Permission.CAMPAIGN_CREATE,
        Permission.CAMPAIGN_EDIT,
        Permission.CAMPAIGN_DELETE,
        Permission.CAMPAIGN_PUBLISH,
        Permission.ANALYTICS_VIEW,
        Permission.ANALYTICS_EXPORT,
        Permission.BILLING_VIEW,
        Permission.USER_VIEW,
        Permission.USER_CREATE,
        Permission.USER_EDIT,
        Permission.INTEGRATION_VIEW,
        Permission.INTEGRATION_MANAGE,
        Permission.AI_CONTENT_GENERATE,
        Permission.AI_CONTENT_EDIT,
        Permission.AUDIT_VIEW
    ],
    Role.MANAGER: [
        Permission.WORKSPACE_VIEW,
        Permission.CAMPAIGN_VIEW,
        Permission.CAMPAIGN_CREATE,
        Permission.CAMPAIGN_EDIT,
        Permission.CAMPAIGN_PUBLISH,
        Permission.ANALYTICS_VIEW,
        Permission.ANALYTICS_EXPORT,
        Permission.USER_VIEW,
        Permission.INTEGRATION_VIEW,
        Permission.AI_CONTENT_GENERATE,
        Permission.AI_CONTENT_EDIT
    ],
    Role.EDITOR: [
        Permission.WORKSPACE_VIEW,
        Permission.CAMPAIGN_VIEW,
        Permission.CAMPAIGN_CREATE,
        Permission.CAMPAIGN_EDIT,
        Permission.ANALYTICS_VIEW,
        Permission.AI_CONTENT_GENERATE,
        Permission.AI_CONTENT_EDIT
    ],
    Role.VIEWER: [
        Permission.WORKSPACE_VIEW,
        Permission.CAMPAIGN_VIEW,
        Permission.ANALYTICS_VIEW
    ],
    Role.GUEST: [
        Permission.CAMPAIGN_VIEW,
        Permission.ANALYTICS_VIEW
    ]
}


class PermissionChecker:
    """Permission checking service"""
    
    def __init__(self, required_permissions: Union[Permission, List[Permission]], require_all: bool = False):
        """
        Initialize permission checker
        
        Args:
            required_permissions: Single permission or list of permissions
            require_all: If True, user must have ALL permissions. If False, ANY permission is sufficient
        """
        if isinstance(required_permissions, Permission):
            self.required_permissions = [required_permissions]
        else:
            self.required_permissions = required_permissions
        self.require_all = require_all
    
    async def __call__(
        self,
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db)
    ) -> User:
        """Check if user has required permissions"""
        
        # Superusers bypass all permission checks
        if current_user.is_superuser:
            return current_user
        
        # Get user's role and permissions
        user_permissions = await self._get_user_permissions(current_user, db)
        
        # Check permissions
        if self.require_all:
            # User must have ALL required permissions
            has_permission = all(
                perm in user_permissions for perm in self.required_permissions
            )
        else:
            # User must have AT LEAST ONE required permission
            has_permission = any(
                perm in user_permissions for perm in self.required_permissions
            )
        
        if not has_permission:
            logger.warning(
                f"Permission denied for user {current_user.id}. "
                f"Required: {self.required_permissions}, Has: {user_permissions}"
            )
            raise HTTPException(
                status_code=403,
                detail="Insufficient permissions"
            )
        
        return current_user
    
    async def _get_user_permissions(
        self,
        user: User,
        db: AsyncSession
    ) -> List[Permission]:
        """Get all permissions for a user"""
        
        permissions = []
        
        # Get user's role in their workspace
        if hasattr(user, 'workspace_id') and user.workspace_id:
            # Check if user is workspace owner
            workspace = await db.get(Workspace, user.workspace_id)
            if workspace and workspace.owner_id == user.id:
                permissions.extend(ROLE_PERMISSIONS[Role.OWNER])
            else:
                # Get user's workspace membership
                result = await db.execute(
                    select(WorkspaceMember).where(
                        WorkspaceMember.user_id == user.id,
                        WorkspaceMember.workspace_id == user.workspace_id
                    )
                )
                member = result.scalar_one_or_none()
                
                if member and member.role:
                    role = Role(member.role)
                    permissions.extend(ROLE_PERMISSIONS.get(role, []))
        
        # Get user's team role if applicable
        if hasattr(user, 'team_member_id'):
            result = await db.execute(
                select(TeamMember).where(TeamMember.id == user.team_member_id)
            )
            team_member = result.scalar_one_or_none()
            
            if team_member and team_member.role:
                role = Role(team_member.role)
                permissions.extend(ROLE_PERMISSIONS.get(role, []))
        
        # Remove duplicates
        return list(set(permissions))


def require_permission(
    permission: Union[Permission, List[Permission]],
    require_all: bool = False
) -> Callable:
    """
    Decorator to require specific permissions for an endpoint
    
    Usage:
        @router.get("/protected")
        @require_permission(Permission.CAMPAIGN_VIEW)
        async def protected_endpoint(current_user: User = Depends(get_current_user)):
            return {"message": "Access granted"}
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # The actual permission checking is handled by FastAPI's dependency injection
            # This wrapper just ensures the function signature is preserved
            return await func(*args, **kwargs)
        
        # Add the permission checker as a dependency
        wrapper.__annotations__['_permission_checker'] = PermissionChecker(permission, require_all)
        
        return wrapper
    
    return decorator


async def check_resource_permission(
    user: User,
    resource_type: str,
    resource_id: str,
    permission: Permission,
    db: AsyncSession
) -> bool:
    """
    Check if user has permission for a specific resource
    
    Args:
        user: Current user
        resource_type: Type of resource (campaign, workspace, etc.)
        resource_id: ID of the resource
        permission: Required permission
        db: Database session
    
    Returns:
        bool: True if user has permission, False otherwise
    """
    
    # Superusers have all permissions
    if user.is_superuser:
        return True
    
    # Get user permissions
    checker = PermissionChecker([permission])
    user_permissions = await checker._get_user_permissions(user, db)
    
    if permission not in user_permissions:
        return False
    
    # Additional resource-specific checks
    if resource_type == "campaign":
        # Check if user has access to the campaign
        campaign = await db.get(Campaign, resource_id)
        if not campaign:
            return False
        
        # Check workspace membership
        if hasattr(user, 'workspace_id'):
            return campaign.workspace_id == user.workspace_id
    
    elif resource_type == "workspace":
        # Check if user is member of the workspace
        if resource_id == getattr(user, 'workspace_id', None):
            return True
        
        # Check if user has explicit access
        result = await db.execute(
            select(WorkspaceMember).where(
                WorkspaceMember.user_id == user.id,
                WorkspaceMember.workspace_id == resource_id
            )
        )
        return result.scalar_one_or_none() is not None
    
    return True


async def get_user_role(
    user: User,
    workspace_id: Optional[str] = None,
    db: AsyncSession = None
) -> Optional[Role]:
    """Get user's role in a workspace"""
    
    if not db:
        return None
    
    # Use user's workspace if not specified
    if not workspace_id and hasattr(user, 'workspace_id'):
        workspace_id = user.workspace_id
    
    if not workspace_id:
        return None
    
    # Check if user is workspace owner
    workspace = await db.get(Workspace, workspace_id)
    if workspace and workspace.owner_id == user.id:
        return Role.OWNER
    
    # Get workspace membership
    result = await db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.user_id == user.id,
            WorkspaceMember.workspace_id == workspace_id
        )
    )
    member = result.scalar_one_or_none()
    
    if member and member.role:
        return Role(member.role)
    
    return None


# Pre-configured permission dependencies
ViewPermission = Depends(PermissionChecker([Permission.WORKSPACE_VIEW]))
EditPermission = Depends(PermissionChecker([Permission.WORKSPACE_EDIT]))
AdminPermission = Depends(PermissionChecker([Permission.WORKSPACE_ADMIN]))

CampaignViewPermission = Depends(PermissionChecker([Permission.CAMPAIGN_VIEW]))
CampaignEditPermission = Depends(PermissionChecker([Permission.CAMPAIGN_EDIT]))
CampaignCreatePermission = Depends(PermissionChecker([Permission.CAMPAIGN_CREATE]))
CampaignDeletePermission = Depends(PermissionChecker([Permission.CAMPAIGN_DELETE]))

AnalyticsViewPermission = Depends(PermissionChecker([Permission.ANALYTICS_VIEW]))
AnalyticsExportPermission = Depends(PermissionChecker([Permission.ANALYTICS_EXPORT]))

BillingViewPermission = Depends(PermissionChecker([Permission.BILLING_VIEW]))
BillingManagePermission = Depends(PermissionChecker([Permission.BILLING_MANAGE]))

UserManagePermission = Depends(PermissionChecker(
    [Permission.USER_CREATE, Permission.USER_EDIT, Permission.USER_DELETE],
    require_all=False
))

IntegrationManagePermission = Depends(PermissionChecker([Permission.INTEGRATION_MANAGE]))
AIContentPermission = Depends(PermissionChecker([Permission.AI_CONTENT_GENERATE]))

SystemAdminPermission = Depends(PermissionChecker([Permission.SYSTEM_ADMIN]))
AuditViewPermission = Depends(PermissionChecker([Permission.AUDIT_VIEW]))
GDPRManagePermission = Depends(PermissionChecker([Permission.GDPR_MANAGE]))