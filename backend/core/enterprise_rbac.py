"""Enterprise Role-Based Access Control (RBAC) for Law Firm Marketing Platform.

Comprehensive RBAC system with legal industry specific roles, permissions,
and compliance features including ethical walls and client access controls.
"""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from enum import Enum
from functools import wraps
from typing import Any, Optional, Set

import redis.asyncio as redis
from fastapi import HTTPException, Request, status
from loguru import logger
from pydantic import BaseModel, Field

from .jwt_auth import Permission, UserRole, jwt_auth
from .security_config import security_settings


class AccessDecision(str, Enum):
    """Access control decision outcomes."""

    ALLOW = "allow"
    DENY = "deny"
    ABSTAIN = "abstain"


class PermissionScope(str, Enum):
    """Permission scope levels."""

    GLOBAL = "global"  # Across entire platform
    FIRM = "firm"  # Within law firm
    CLIENT = "client"  # Specific client
    MATTER = "matter"  # Specific matter/case
    DEPARTMENT = "department"  # Within department
    TEAM = "team"  # Within team


class RBACPolicy(BaseModel):
    """RBAC policy definition."""

    policy_id: str
    name: str
    description: str
    effect: AccessDecision
    roles: set[UserRole] = Field(default_factory=set)
    permissions: Set[Permission] = Field(default_factory=set)
    resources: Set[str] = Field(default_factory=set)
    conditions: dict[str, Any] = Field(default_factory=dict)
    scope: PermissionScope = PermissionScope.FIRM

    # Legal industry specific
    ethical_wall_groups: set[str] = Field(default_factory=set)
    client_restrictions: Set[str] = Field(default_factory=set)
    matter_restrictions: Set[str] = Field(default_factory=set)
    confidentiality_level: str = "standard"

    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    created_by: str
    is_active: bool = True


class AccessContext(BaseModel):
    """Context information for access decisions."""

    user_id: str
    firm_id: str
    roles: set[UserRole]
    permissions: Set[Permission]

    # Request context
    resource: str
    action: str
    ip_address: str
    user_agent: str

    # Legal context
    client_id: str | None = None
    matter_id: Optional[str] = None
    ethical_wall_groups: Set[str] = Field(default_factory=set)
    confidentiality_clearance: str = "standard"

    # Time context
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    business_hours: bool = True

    # Additional metadata
    metadata: dict[str, Any] = Field(default_factory=dict)


class EnterpriseRBAC:
    """Enterprise Role-Based Access Control system."""

    def __init__(self):
        self.redis_client: redis.Redis | None = None
        self._initialized = False

        # Policy cache
        self.policy_cache: dict[str, RBACPolicy] = {}
        self.cache_ttl = 300  # 5 minutes
        self.last_cache_refresh = datetime.now(UTC)

        # Built-in policies for law firms
        self.builtin_policies = self._initialize_builtin_policies()

    async def initialize(self):
        """Initialize RBAC system."""
        if self._initialized:
            return

        try:
            # Initialize Redis connection
            self.redis_client = redis.from_url(
                security_settings.redis_url + "/2",  # Use database 2 for RBAC
                encoding="utf-8",
                decode_responses=True,
                max_connections=20,
                retry_on_timeout=True,
                socket_connect_timeout=5,
                health_check_interval=30,
            )

            # Test connection
            await self.redis_client.ping()

            # Load built-in policies
            await self._load_builtin_policies()

            # Initialize policy cache
            await self._refresh_policy_cache()

            self._initialized = True
            logger.info("Enterprise RBAC system initialized")

        except Exception as e:
            logger.error(f"Failed to initialize RBAC system: {e}")
            raise

    def _initialize_builtin_policies(self) -> list[RBACPolicy]:
        """Initialize built-in policies for law firms."""
        return [
            # Super Admin - Full access
            RBACPolicy(
                policy_id="super_admin_full_access",
                name="Super Admin Full Access",
                description="Super administrators have unrestricted access",
                effect=AccessDecision.ALLOW,
                roles={UserRole.SUPER_ADMIN},
                permissions=set(Permission),  # All permissions
                resources={"*"},  # All resources
                scope=PermissionScope.GLOBAL,
                created_by="system",
                confidentiality_level="attorney_client_privileged",
            ),
            # Firm Admin - Firm-wide access
            RBACPolicy(
                policy_id="firm_admin_access",
                name="Firm Admin Access",
                description="Firm administrators manage their firm",
                effect=AccessDecision.ALLOW,
                roles={UserRole.FIRM_ADMIN},
                permissions={
                    Permission.VIEW_CLIENT_DATA,
                    Permission.MODIFY_CLIENT_DATA,
                    Permission.VIEW_CASES,
                    Permission.CREATE_CASES,
                    Permission.MODIFY_CASES,
                    Permission.VIEW_BILLING,
                    Permission.MODIFY_BILLING,
                    Permission.VIEW_CAMPAIGNS,
                    Permission.CREATE_CAMPAIGNS,
                    Permission.MODIFY_CAMPAIGNS,
                    Permission.LAUNCH_CAMPAIGNS,
                    Permission.MANAGE_USERS,
                    Permission.VIEW_AUDIT_LOGS,
                    Permission.COMPLIANCE_REPORTING,
                },
                resources={
                    "clients/*",
                    "cases/*",
                    "billing/*",
                    "campaigns/*",
                    "users/*",
                },
                scope=PermissionScope.FIRM,
                created_by="system",
                confidentiality_level="confidential",
            ),
            # Attorney - Client and case access
            RBACPolicy(
                policy_id="attorney_client_access",
                name="Attorney Client Access",
                description="Attorneys access assigned clients and cases",
                effect=AccessDecision.ALLOW,
                roles={UserRole.ATTORNEY},
                permissions={
                    Permission.VIEW_CLIENT_DATA,
                    Permission.MODIFY_CLIENT_DATA,
                    Permission.VIEW_CASES,
                    Permission.CREATE_CASES,
                    Permission.MODIFY_CASES,
                    Permission.VIEW_BILLING,
                    Permission.VIEW_CAMPAIGNS,
                    Permission.CREATE_CAMPAIGNS,
                    Permission.MODIFY_CAMPAIGNS,
                },
                resources={
                    "clients/assigned/*",
                    "cases/assigned/*",
                    "billing/assigned/*",
                },
                scope=PermissionScope.CLIENT,
                conditions={
                    "client_assignment_required": True,
                    "ethical_wall_check": True,
                },
                created_by="system",
                confidentiality_level="attorney_client_privileged",
            ),
            # Paralegal - Limited access
            RBACPolicy(
                policy_id="paralegal_access",
                name="Paralegal Access",
                description="Paralegals support attorneys with limited access",
                effect=AccessDecision.ALLOW,
                roles={UserRole.PARALEGAL},
                permissions={
                    Permission.VIEW_CLIENT_DATA,
                    Permission.MODIFY_CLIENT_DATA,
                    Permission.VIEW_CASES,
                    Permission.MODIFY_CASES,
                    Permission.VIEW_BILLING,
                    Permission.VIEW_CAMPAIGNS,
                },
                resources={"clients/assigned/*", "cases/assigned/*"},
                scope=PermissionScope.CLIENT,
                conditions={
                    "client_assignment_required": True,
                    "attorney_supervision": True,
                },
                created_by="system",
                confidentiality_level="confidential",
            ),
            # Client - View only their data
            RBACPolicy(
                policy_id="client_self_access",
                name="Client Self Access",
                description="Clients can view their own data only",
                effect=AccessDecision.ALLOW,
                roles={UserRole.CLIENT},
                permissions={Permission.VIEW_CAMPAIGNS},
                resources={"campaigns/own/*"},
                scope=PermissionScope.CLIENT,
                conditions={"self_access_only": True},
                created_by="system",
                confidentiality_level="internal",
            ),
            # Compliance Officer - Audit and compliance access
            RBACPolicy(
                policy_id="compliance_officer_access",
                name="Compliance Officer Access",
                description="Compliance officers monitor and audit",
                effect=AccessDecision.ALLOW,
                roles={UserRole.COMPLIANCE_OFFICER},
                permissions={
                    Permission.VIEW_CLIENT_DATA,
                    Permission.VIEW_AUDIT_LOGS,
                    Permission.DATA_RETENTION_MANAGEMENT,
                    Permission.COMPLIANCE_REPORTING,
                    Permission.ETHICAL_WALL_MANAGEMENT,
                },
                resources={"audit/*", "compliance/*", "clients/*"},
                scope=PermissionScope.FIRM,
                created_by="system",
                confidentiality_level="confidential",
            ),
            # Ethical Wall Restriction
            RBACPolicy(
                policy_id="ethical_wall_restriction",
                name="Ethical Wall Restriction",
                description="Prevent access across ethical walls",
                effect=AccessDecision.DENY,
                roles=set(),  # Applies to all roles
                permissions=set(),  # All permissions affected
                resources={"clients/*", "cases/*"},
                scope=PermissionScope.CLIENT,
                conditions={"ethical_wall_violation": True},
                created_by="system",
            ),
        ]

    async def _load_builtin_policies(self):
        """Load built-in policies into Redis."""
        for policy in self.builtin_policies:
            policy_key = f"rbac:policy:{policy.policy_id}"

            # Check if policy already exists
            if not await self.redis_client.exists(policy_key):
                await self.redis_client.setex(
                    policy_key,
                    int(timedelta(days=365).total_seconds()),  # 1 year expiry
                    policy.model_dump_json(),
                )
                logger.info(f"Loaded built-in policy: {policy.name}")

    async def _refresh_policy_cache(self):
        """Refresh policy cache from Redis."""
        pattern = "rbac:policy:*"
        keys = await self.redis_client.keys(pattern)

        new_cache = {}
        for key in keys:
            policy_json = await self.redis_client.get(key)
            if policy_json:
                try:
                    policy = RBACPolicy.model_validate_json(policy_json)
                    if policy.is_active:
                        new_cache[policy.policy_id] = policy
                except Exception as e:
                    logger.error(f"Error loading policy from {key}: {e}")

        self.policy_cache = new_cache
        self.last_cache_refresh = datetime.now(UTC)

        logger.info(f"Refreshed RBAC policy cache with {len(new_cache)} policies")

    async def check_access(self, context: AccessContext) -> AccessDecision:
        """Main access control decision point."""
        # Refresh cache if needed
        if (
            datetime.now(UTC) - self.last_cache_refresh
        ).total_seconds() > self.cache_ttl:
            await self._refresh_policy_cache()

        # Collect applicable policies
        applicable_policies = await self._get_applicable_policies(context)

        # Evaluate policies in order of precedence
        decision = AccessDecision.ABSTAIN

        # Check for explicit DENY policies first
        for policy in applicable_policies:
            if policy.effect == AccessDecision.DENY:
                if await self._evaluate_policy(policy, context):
                    # Log denial
                    await self._log_access_decision(
                        context,
                        AccessDecision.DENY,
                        policy.policy_id,
                        f"Denied by policy: {policy.name}",
                    )
                    return AccessDecision.DENY

        # Check for ALLOW policies
        for policy in applicable_policies:
            if policy.effect == AccessDecision.ALLOW:
                if await self._evaluate_policy(policy, context):
                    decision = AccessDecision.ALLOW
                    # Log approval
                    await self._log_access_decision(
                        context,
                        AccessDecision.ALLOW,
                        policy.policy_id,
                        f"Allowed by policy: {policy.name}",
                    )
                    break

        # Default deny if no ALLOW policy matches
        if decision == AccessDecision.ABSTAIN:
            decision = AccessDecision.DENY
            await self._log_access_decision(
                context,
                AccessDecision.DENY,
                "default",
                "Default deny - no matching ALLOW policy",
            )

        return decision

    async def _get_applicable_policies(
        self,
        context: AccessContext,
    ) -> list[RBACPolicy]:
        """Get policies applicable to the given context."""
        applicable = []

        for policy in self.policy_cache.values():
            if not policy.is_active:
                continue

            # Check if user has any of the required roles
            if policy.roles and not policy.roles.intersection(context.roles):
                continue

            # Check if resource matches
            if policy.resources and not self._resource_matches(
                context.resource,
                policy.resources,
            ):
                continue

            # Check if permission is covered
            if policy.permissions and not policy.permissions.intersection(
                context.permissions,
            ):
                continue

            applicable.append(policy)

        # Sort by priority (DENY policies first, then by specificity)
        applicable.sort(
            key=lambda p: (
                0 if p.effect == AccessDecision.DENY else 1,
                -len(p.conditions),  # More conditions = higher priority
                p.scope.value,  # More specific scope = higher priority
            ),
        )

        return applicable

    def _resource_matches(self, resource: str, patterns: set[str]) -> bool:
        """Check if resource matches any of the patterns."""
        import fnmatch

        for pattern in patterns:
            if pattern == "*" or fnmatch.fnmatch(resource, pattern):
                return True
        return False

    async def _evaluate_policy(
        self,
        policy: RBACPolicy,
        context: AccessContext,
    ) -> bool:
        """Evaluate if policy conditions are met."""

        # Check basic conditions
        conditions = policy.conditions

        # Client assignment check
        if conditions.get("client_assignment_required", False):
            if not await self._check_client_assignment(
                context.user_id,
                context.client_id,
            ):
                return False

        # Self-access only check
        if conditions.get("self_access_only", False):
            if context.client_id != context.user_id:
                return False

        # Ethical wall check
        if conditions.get("ethical_wall_check", False):
            if not await self._check_ethical_wall_compliance(context):
                return False

        # Ethical wall violation check (for DENY policies)
        if conditions.get("ethical_wall_violation", False):
            if await self._check_ethical_wall_violation(context):
                return True  # Policy matches (will deny access)

        # Business hours check
        if conditions.get("business_hours_only", False):
            if not context.business_hours:
                return False

        # Confidentiality level check
        required_clearance = policy.confidentiality_level
        return not (
            required_clearance
            and not self._check_confidentiality_clearance(
                context.confidentiality_clearance, required_clearance
            )
        )

    async def _check_client_assignment(
        self, user_id: str, client_id: Optional[str]
    ) -> bool:
        """Check if user is assigned to the client."""
        if not client_id:
            return False

        assignment_key = f"client_assignment:{client_id}:{user_id}"
        return await self.redis_client.exists(assignment_key) > 0

    async def _check_ethical_wall_compliance(self, context: AccessContext) -> bool:
        """Check if access violates ethical walls."""
        if not context.client_id:
            return True  # No client involved

        # Get user's ethical wall groups
        user_walls_key = f"user_ethical_walls:{context.firm_id}:{context.user_id}"
        user_walls = await self.redis_client.smembers(user_walls_key)

        # Get client's restricted walls
        client_walls_key = f"client_ethical_walls:{context.client_id}"
        client_restricted_walls = await self.redis_client.smembers(client_walls_key)

        # Check for conflicts
        return all(wall not in client_restricted_walls for wall in user_walls)

    async def _check_ethical_wall_violation(self, context: AccessContext) -> bool:
        """Check if there is an ethical wall violation (inverse of compliance check)."""
        return not await self._check_ethical_wall_compliance(context)

    def _check_confidentiality_clearance(
        self,
        user_clearance: str,
        required_clearance: str,
    ) -> bool:
        """Check if user has sufficient confidentiality clearance."""
        clearance_hierarchy = {
            "public": 0,
            "internal": 1,
            "confidential": 2,
            "attorney_client_privileged": 3,
        }

        user_level = clearance_hierarchy.get(user_clearance, 0)
        required_level = clearance_hierarchy.get(required_clearance, 0)

        return user_level >= required_level

    async def _log_access_decision(
        self,
        context: AccessContext,
        decision: AccessDecision,
        policy_id: str,
        reason: str,
    ):
        """Log access control decisions for audit."""
        log_entry = {
            "timestamp": context.timestamp.isoformat(),
            "event_type": "rbac_access_decision",
            "user_id": context.user_id,
            "firm_id": context.firm_id,
            "resource": context.resource,
            "action": context.action,
            "decision": decision.value,
            "policy_id": policy_id,
            "reason": reason,
            "client_id": context.client_id,
            "matter_id": context.matter_id,
            "ip_address": context.ip_address,
            "user_agent": context.user_agent[:100] if context.user_agent else None,
        }

        # Store in audit log
        audit_key = f"rbac_audit:{context.firm_id}"
        await self.redis_client.lpush(audit_key, log_entry)
        await self.redis_client.ltrim(audit_key, 0, 9999)  # Keep last 10k entries

        # Set retention based on compliance requirements
        retention_seconds = int(
            timedelta(
                days=security_settings.audit_config.log_retention_days,
            ).total_seconds()
        )
        await self.redis_client.expire(audit_key, retention_seconds)

        # Log to application logger
        logger.info(
            f"RBAC {decision.value}: {context.user_id} -> {context.resource} "
            f"({context.action}) - {reason}",
        )

    async def close(self):
        """Close Redis connections."""
        if self.redis_client:
            await self.redis_client.aclose()


def require_permission(permission: Permission, resource_pattern: str = "*"):
    """Decorator to require specific permission for endpoint access."""

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Extract request from args/kwargs
            request = None
            for arg in args:
                if isinstance(arg, Request):
                    request = arg
                    break

            if not request:
                # Try to get from kwargs
                request = kwargs.get("request")

            if not request:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Request object not found",
                )

            # Get current user from JWT
            auth_header = request.headers.get("authorization")
            if not auth_header or not auth_header.startswith("Bearer "):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Missing or invalid authorization header",
                )

            token = auth_header[7:]  # Remove "Bearer " prefix

            try:
                payload = await jwt_auth.verify_token(token)

                # Create access context
                context = AccessContext(
                    user_id=payload.sub,
                    firm_id=payload.firm_id,
                    roles=set(payload.roles),
                    permissions=set(payload.permissions),
                    resource=resource_pattern,
                    action=permission.value,
                    ip_address=request.client.host if request.client else "unknown",
                    user_agent=request.headers.get("user-agent", "unknown"),
                    client_id=request.headers.get("x-client-id"),
                    matter_id=request.headers.get("x-matter-id"),
                    ethical_wall_groups=set(payload.ethical_wall_groups or []),
                    confidentiality_clearance=getattr(
                        payload,
                        "confidentiality_clearance",
                        "standard",
                    ),
                )

                # Check access
                rbac = enterprise_rbac
                if not rbac._initialized:
                    await rbac.initialize()

                decision = await rbac.check_access(context)

                if decision != AccessDecision.ALLOW:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail=f"Access denied: Insufficient permissions for {permission.value}",
                    )

                # Add user context to request state
                request.state.user_id = payload.sub
                request.state.firm_id = payload.firm_id
                request.state.roles = payload.roles
                request.state.permissions = payload.permissions

                return await func(*args, **kwargs)

            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"RBAC permission check failed: {e}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Permission check failed",
                )

        return wrapper

    return decorator


def require_role(role: UserRole):
    """Decorator to require specific role for endpoint access."""

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # This is a simplified version - in practice, you'd use the same
            # pattern as require_permission but check roles instead
            request = None
            for arg in args:
                if isinstance(arg, Request):
                    request = arg
                    break

            if not request:
                request = kwargs.get("request")

            if not request:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Request object not found",
                )

            # Get and verify JWT token (similar to require_permission)
            auth_header = request.headers.get("authorization")
            if not auth_header or not auth_header.startswith("Bearer "):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Missing or invalid authorization header",
                )

            token = auth_header[7:]
            payload = await jwt_auth.verify_token(token)

            # Check if user has required role
            if role not in payload.roles:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Access denied: Role {role.value} required",
                )

            # Add user context to request state
            request.state.user_id = payload.sub
            request.state.firm_id = payload.firm_id
            request.state.roles = payload.roles

            return await func(*args, **kwargs)

        return wrapper

    return decorator


# Global RBAC instance
enterprise_rbac = EnterpriseRBAC()
