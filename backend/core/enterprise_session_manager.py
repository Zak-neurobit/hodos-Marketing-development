"""
Enterprise Session Management System for Law Firm Marketing Platform
Multi-tenant isolation, ethical walls, and comprehensive audit logging.
"""

import json
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any, Dict, List, Optional, Set

import redis.asyncio as redis
from fastapi import Request, Response
from loguru import logger
from pydantic import BaseModel, Field

from .security_config import AuditLevel, security_settings


class EthicalWallGroup(BaseModel):
    """Ethical wall group configuration"""
    group_id: str
    name: str
    description: str
    members: Set[str] = Field(default_factory=set)  # User IDs
    restricted_clients: Set[str] = Field(default_factory=set)  # Client IDs
    restricted_matters: Set[str] = Field(default_factory=set)  # Matter/Case IDs
    created_at: datetime
    created_by: str
    is_active: bool = True


class ClientAccessControl(BaseModel):
    """Client-specific access control"""
    client_id: str
    client_name: str
    assigned_attorneys: Set[str] = Field(default_factory=set)
    assigned_paralegals: Set[str] = Field(default_factory=set)
    assigned_assistants: Set[str] = Field(default_factory=set)
    confidentiality_level: str = "standard"  # standard, high, attorney-client-privileged
    ethical_wall_groups: Set[str] = Field(default_factory=set)
    data_classification: str = "confidential"
    retention_period_years: int = 7
    cross_border_restrictions: bool = False
    created_at: datetime
    last_modified: datetime


class SessionData(BaseModel):
    """Enhanced session data with law firm specific fields"""
    # Basic session info
    user_id: str
    email: str
    firm_id: str
    roles: List[str]
    session_id: str
    
    # Security info
    ip_address: str
    user_agent: str
    device_fingerprint: str
    csrf_token: str
    created_at: datetime
    last_activity: datetime
    expires_at: datetime
    is_active: bool = True
    
    # Multi-factor authentication
    mfa_verified: bool = False
    mfa_method: Optional[str] = None
    mfa_verified_at: Optional[datetime] = None
    
    # Law firm specific
    attorney_bar_number: Optional[str] = None
    practice_areas: List[str] = Field(default_factory=list)
    client_access_list: Set[str] = Field(default_factory=set)  # Clients this session can access
    matter_access_list: Set[str] = Field(default_factory=set)  # Matters/cases this session can access
    ethical_wall_groups: Set[str] = Field(default_factory=set)
    confidentiality_clearance: str = "standard"
    
    # Session restrictions
    max_idle_minutes: int = 30
    require_periodic_reauth: bool = False
    periodic_reauth_minutes: int = 120
    last_reauth: Optional[datetime] = None
    
    # Compliance tracking
    data_access_log: List[Dict[str, Any]] = Field(default_factory=list)
    billing_time_tracking: bool = False
    billable_time_start: Optional[datetime] = None


class SessionAuditEvent(BaseModel):
    """Session audit event"""
    event_id: str
    session_id: str
    user_id: str
    firm_id: str
    event_type: str
    event_description: str
    timestamp: datetime
    ip_address: str
    user_agent: str
    
    # Data access details
    accessed_client_ids: Set[str] = Field(default_factory=set)
    accessed_matter_ids: Set[str] = Field(default_factory=set)
    data_classification: Optional[str] = None
    
    # Compliance details
    ethical_wall_check: bool = True
    confidentiality_level: str = "standard"
    cross_border_transfer: bool = False
    retention_required: bool = True


class EnterpriseSessionManager:
    """Enterprise session manager with multi-tenant isolation and compliance"""
    
    def __init__(self):
        self.redis_client: Optional[redis.Redis] = None
        self._initialized = False
        
        # Cache for frequently accessed data
        self.client_access_cache: Dict[str, ClientAccessControl] = {}
        self.ethical_wall_cache: Dict[str, EthicalWallGroup] = {}
        self.cache_ttl = 300  # 5 minutes
        self.last_cache_refresh = datetime.now(UTC)
    
    async def initialize(self):
        """Initialize the session manager"""
        if self._initialized:
            return
        
        try:
            # Initialize Redis connection with specific database for sessions
            self.redis_client = redis.from_url(
                security_settings.redis_url + "/1",  # Use database 1 for sessions
                encoding="utf-8",
                decode_responses=True,
                max_connections=20,
                retry_on_timeout=True,
                socket_connect_timeout=5,
                health_check_interval=30
            )
            
            # Test connection
            await self.redis_client.ping()
            
            # Initialize compliance structures
            await self._initialize_compliance_structures()
            
            self._initialized = True
            logger.info("Enterprise session manager initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize session manager: {e}")
            raise
    
    async def _initialize_compliance_structures(self):
        """Initialize compliance and ethical wall structures"""
        # Create default ethical wall groups if they don't exist
        default_groups = [
            {
                "group_id": "default_isolation",
                "name": "Default Isolation",
                "description": "Default ethical wall for conflict separation",
                "members": set(),
                "restricted_clients": set(),
                "restricted_matters": set(),
                "created_at": datetime.now(UTC),
                "created_by": "system",
                "is_active": True
            }
        ]
        
        for group_data in default_groups:
            key = f"ethical_wall:{group_data['group_id']}"
            if not await self.redis_client.exists(key):
                group = EthicalWallGroup(**group_data)
                await self.redis_client.setex(
                    key,
                    int(timedelta(days=365).total_seconds()),  # 1 year expiry
                    group.model_dump_json()
                )
    
    async def create_session(
        self,
        user_id: str,
        email: str,
        firm_id: str,
        roles: List[str],
        request: Request,
        attorney_bar_number: Optional[str] = None,
        practice_areas: Optional[List[str]] = None,
        confidentiality_clearance: str = "standard"
    ) -> str:
        """Create new session with law firm compliance"""
        
        session_id = secrets.token_urlsafe(32)
        csrf_token = secrets.token_urlsafe(32)
        
        # Extract request information
        ip_address = self._get_client_ip(request)
        user_agent = request.headers.get("user-agent", "unknown")
        device_fingerprint = self._generate_device_fingerprint(request)
        
        now = datetime.now(UTC)
        
        # Get user's client access permissions
        client_access_list = await self._get_user_client_access(user_id, firm_id, roles)
        matter_access_list = await self._get_user_matter_access(user_id, firm_id, roles)
        ethical_wall_groups = await self._get_user_ethical_walls(user_id, firm_id)
        
        # Determine session timeout based on role
        role_based_timeout = self._get_role_based_timeout(roles)
        expires_at = now + timedelta(minutes=role_based_timeout)
        
        # Create session data
        session_data = SessionData(
            user_id=user_id,
            email=email,
            firm_id=firm_id,
            roles=roles,
            session_id=session_id,
            ip_address=ip_address,
            user_agent=user_agent,
            device_fingerprint=device_fingerprint,
            csrf_token=csrf_token,
            created_at=now,
            last_activity=now,
            expires_at=expires_at,
            attorney_bar_number=attorney_bar_number,
            practice_areas=practice_areas or [],
            client_access_list=client_access_list,
            matter_access_list=matter_access_list,
            ethical_wall_groups=ethical_wall_groups,
            confidentiality_clearance=confidentiality_clearance,
            max_idle_minutes=self._get_role_based_idle_timeout(roles)
        )
        
        # Store session with multi-tenant isolation
        session_key = self._get_session_key(session_id, firm_id)
        await self.redis_client.setex(
            session_key,
            int(timedelta(minutes=role_based_timeout).total_seconds()),
            session_data.model_dump_json()
        )
        
        # Add to user's active sessions list
        user_sessions_key = self._get_user_sessions_key(user_id, firm_id)
        await self.redis_client.sadd(user_sessions_key, session_id)
        await self.redis_client.expire(user_sessions_key, int(timedelta(minutes=role_based_timeout).total_seconds()))
        
        # Enforce concurrent session limit
        await self._enforce_concurrent_session_limit(user_id, firm_id, session_id)
        
        # Log session creation
        await self._log_session_event(
            session_id, user_id, firm_id,
            "session_created",
            "User session created successfully",
            ip_address, user_agent,
            {
                "roles": roles,
                "confidentiality_clearance": confidentiality_clearance,
                "client_access_count": len(client_access_list),
                "ethical_wall_groups": list(ethical_wall_groups)
            }
        )
        
        return session_id
    
    async def get_session(self, session_id: str, firm_id: str) -> Optional[SessionData]:
        """Get session with multi-tenant isolation"""
        session_key = self._get_session_key(session_id, firm_id)
        
        session_json = await self.redis_client.get(session_key)
        if not session_json:
            return None
        
        try:
            session_data = SessionData.model_validate_json(session_json)
            
            # Check if session is expired or inactive
            now = datetime.now(UTC)
            if not session_data.is_active or session_data.expires_at < now:
                await self.invalidate_session(session_id, firm_id, "expired")
                return None
            
            # Check idle timeout
            idle_minutes = (now - session_data.last_activity).total_seconds() / 60
            if idle_minutes > session_data.max_idle_minutes:
                await self.invalidate_session(session_id, firm_id, "idle_timeout")
                return None
            
            return session_data
            
        except Exception as e:
            logger.error(f"Error parsing session data: {e}")
            await self.redis_client.delete(session_key)
            return None
    
    async def validate_session(
        self,
        session_id: str,
        firm_id: str,
        request: Request,
        require_mfa: bool = False
    ) -> Optional[SessionData]:
        """Validate session with security checks"""
        session = await self.get_session(session_id, firm_id)
        if not session:
            return None
        
        current_ip = self._get_client_ip(request)
        current_fingerprint = self._generate_device_fingerprint(request)
        
        # IP address validation (can be configured to be strict or lenient)
        if security_settings.session_config.enforce_ip_binding and session.ip_address != current_ip:
            await self._log_session_event(
                session_id, session.user_id, firm_id,
                "session_ip_mismatch",
                "Session IP address changed",
                current_ip, request.headers.get("user-agent", "unknown"),
                {
                    "original_ip": session.ip_address,
                    "current_ip": current_ip,
                    "security_action": "session_invalidated"
                }
            )
            await self.invalidate_session(session_id, firm_id, "ip_mismatch")
            return None
        
        # Device fingerprint validation
        if (security_settings.session_config.enforce_device_fingerprinting and 
            session.device_fingerprint != current_fingerprint):
            await self._log_session_event(
                session_id, session.user_id, firm_id,
                "session_device_mismatch",
                "Session device fingerprint changed",
                current_ip, request.headers.get("user-agent", "unknown"),
                {
                    "original_fingerprint": session.device_fingerprint[:16],
                    "current_fingerprint": current_fingerprint[:16],
                    "security_action": "session_invalidated"
                }
            )
            await self.invalidate_session(session_id, firm_id, "device_mismatch")
            return None
        
        # MFA validation for privileged operations
        if require_mfa and not session.mfa_verified:
            return None
        
        # Check if periodic re-authentication is required
        if session.require_periodic_reauth:
            if session.last_reauth:
                minutes_since_reauth = (datetime.now(UTC) - session.last_reauth).total_seconds() / 60
                if minutes_since_reauth > session.periodic_reauth_minutes:
                    return None
        
        return session
    
    async def refresh_session(
        self,
        session_id: str,
        firm_id: str,
        request: Request
    ) -> Optional[SessionData]:
        """Refresh session activity and extend timeout"""
        session = await self.validate_session(session_id, firm_id, request)
        if not session:
            return None
        
        # Update activity timestamp
        now = datetime.now(UTC)
        session.last_activity = now
        
        # Extend expiration
        role_based_timeout = self._get_role_based_timeout(session.roles)
        session.expires_at = now + timedelta(minutes=role_based_timeout)
        
        # Store updated session
        session_key = self._get_session_key(session_id, firm_id)
        await self.redis_client.setex(
            session_key,
            int(timedelta(minutes=role_based_timeout).total_seconds()),
            session.model_dump_json()
        )
        
        return session
    
    async def invalidate_session(
        self,
        session_id: str,
        firm_id: str,
        reason: str = "user_logout"
    ) -> bool:
        """Invalidate session with audit logging"""
        
        # Get session data before deletion for logging
        session = await self.get_session(session_id, firm_id)
        
        # Delete session
        session_key = self._get_session_key(session_id, firm_id)
        deleted = await self.redis_client.delete(session_key)
        
        if session:
            # Remove from user's active sessions
            user_sessions_key = self._get_user_sessions_key(session.user_id, firm_id)
            await self.redis_client.srem(user_sessions_key, session_id)
            
            # Log session termination
            await self._log_session_event(
                session_id, session.user_id, firm_id,
                "session_terminated",
                f"Session invalidated: {reason}",
                session.ip_address, session.user_agent,
                {"reason": reason, "session_duration_minutes": int((datetime.now(UTC) - session.created_at).total_seconds() / 60)}
            )
        
        return deleted > 0
    
    async def check_client_access(
        self,
        session_id: str,
        firm_id: str,
        client_id: str,
        operation: str = "view"
    ) -> bool:
        """Check if session has access to specific client data"""
        session = await self.get_session(session_id, firm_id)
        if not session:
            return False
        
        # Check if user has access to this client
        if client_id not in session.client_access_list:
            await self._log_access_denial(
                session_id, session.user_id, firm_id,
                "client_access_denied",
                f"Access denied to client {client_id}",
                {"client_id": client_id, "operation": operation}
            )
            return False
        
        # Check ethical wall restrictions
        if not await self._check_ethical_wall_compliance(session.user_id, firm_id, client_id):
            await self._log_access_denial(
                session_id, session.user_id, firm_id,
                "ethical_wall_violation",
                f"Ethical wall violation for client {client_id}",
                {"client_id": client_id, "operation": operation}
            )
            return False
        
        # Log successful access
        await self._log_data_access(
            session_id, session.user_id, firm_id,
            "client_data_accessed",
            f"Client data accessed: {client_id}",
            {client_id}, set(), operation
        )
        
        return True
    
    async def check_matter_access(
        self,
        session_id: str,
        firm_id: str,
        matter_id: str,
        operation: str = "view"
    ) -> bool:
        """Check if session has access to specific matter/case data"""
        session = await self.get_session(session_id, firm_id)
        if not session:
            return False
        
        # Check if user has access to this matter
        if matter_id not in session.matter_access_list:
            await self._log_access_denial(
                session_id, session.user_id, firm_id,
                "matter_access_denied",
                f"Access denied to matter {matter_id}",
                {"matter_id": matter_id, "operation": operation}
            )
            return False
        
        # Log successful access
        await self._log_data_access(
            session_id, session.user_id, firm_id,
            "matter_data_accessed",
            f"Matter data accessed: {matter_id}",
            set(), {matter_id}, operation
        )
        
        return True
    
    async def log_billable_time_start(self, session_id: str, firm_id: str):
        """Start billable time tracking for session"""
        session = await self.get_session(session_id, firm_id)
        if session:
            session.billing_time_tracking = True
            session.billable_time_start = datetime.now(UTC)
            
            session_key = self._get_session_key(session_id, firm_id)
            await self.redis_client.setex(
                session_key,
                int((session.expires_at - datetime.now(UTC)).total_seconds()),
                session.model_dump_json()
            )
    
    async def log_billable_time_end(self, session_id: str, firm_id: str, client_id: str, matter_id: str) -> Optional[float]:
        """End billable time tracking and return duration in hours"""
        session = await self.get_session(session_id, firm_id)
        if not session or not session.billing_time_tracking or not session.billable_time_start:
            return None
        
        end_time = datetime.now(UTC)
        duration_hours = (end_time - session.billable_time_start).total_seconds() / 3600
        
        # Log billable time entry
        await self._log_session_event(
            session_id, session.user_id, firm_id,
            "billable_time_logged",
            f"Billable time logged: {duration_hours:.2f} hours",
            session.ip_address, session.user_agent,
            {
                "client_id": client_id,
                "matter_id": matter_id,
                "duration_hours": duration_hours,
                "start_time": session.billable_time_start.isoformat(),
                "end_time": end_time.isoformat()
            }
        )
        
        # Reset tracking
        session.billing_time_tracking = False
        session.billable_time_start = None
        
        session_key = self._get_session_key(session_id, firm_id)
        await self.redis_client.setex(
            session_key,
            int((session.expires_at - datetime.now(UTC)).total_seconds()),
            session.model_dump_json()
        )
        
        return duration_hours
    
    def _get_session_key(self, session_id: str, firm_id: str) -> str:
        """Get Redis key for session with multi-tenant isolation"""
        return f"session:{firm_id}:{session_id}"
    
    def _get_user_sessions_key(self, user_id: str, firm_id: str) -> str:
        """Get Redis key for user's sessions with multi-tenant isolation"""
        return f"user_sessions:{firm_id}:{user_id}"
    
    def _get_client_ip(self, request: Request) -> str:
        """Extract client IP from request"""
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip
        
        return getattr(request.client, "host", "unknown")
    
    def _generate_device_fingerprint(self, request: Request) -> str:
        """Generate device fingerprint from request headers"""
        import hashlib
        
        fingerprint_data = [
            request.headers.get("user-agent", ""),
            request.headers.get("accept-language", ""),
            request.headers.get("accept-encoding", ""),
            request.headers.get("sec-ch-ua", ""),
            request.headers.get("sec-ch-ua-platform", ""),
        ]
        
        combined = "|".join(fingerprint_data)
        return hashlib.sha256(combined.encode()).hexdigest()
    
    def _get_role_based_timeout(self, roles: List[str]) -> int:
        """Get session timeout based on user roles"""
        if "super_admin" in roles or "firm_admin" in roles:
            return security_settings.session_config.admin_session_expire_minutes
        elif "attorney" in roles:
            return security_settings.session_config.attorney_session_expire_minutes
        elif "paralegal" in roles or "legal_assistant" in roles:
            return security_settings.session_config.paralegal_session_expire_minutes
        else:
            return security_settings.session_config.access_token_expire_minutes
    
    def _get_role_based_idle_timeout(self, roles: List[str]) -> int:
        """Get idle timeout based on user roles"""
        if "super_admin" in roles or "firm_admin" in roles:
            return 15  # 15 minutes for admins
        elif "attorney" in roles:
            return 30  # 30 minutes for attorneys
        else:
            return 20  # 20 minutes for others
    
    async def _get_user_client_access(self, user_id: str, firm_id: str, roles: List[str]) -> Set[str]:
        """Get list of clients this user can access"""
        # This would typically query the database for user's assigned clients
        # For now, return a mock implementation
        if "super_admin" in roles or "firm_admin" in roles:
            # Admins can access all clients in the firm
            pattern = f"client_access:{firm_id}:*"
            keys = await self.redis_client.keys(pattern)
            return {key.split(":")[-1] for key in keys}
        else:
            # Regular users have specific client assignments
            user_clients_key = f"user_clients:{firm_id}:{user_id}"
            clients = await self.redis_client.smembers(user_clients_key)
            return set(clients)
    
    async def _get_user_matter_access(self, user_id: str, firm_id: str, roles: List[str]) -> Set[str]:
        """Get list of matters/cases this user can access"""
        # This would typically query the database for user's assigned matters
        # For now, return a mock implementation
        if "super_admin" in roles or "firm_admin" in roles:
            # Admins can access all matters in the firm
            pattern = f"matter_access:{firm_id}:*"
            keys = await self.redis_client.keys(pattern)
            return {key.split(":")[-1] for key in keys}
        else:
            # Regular users have specific matter assignments
            user_matters_key = f"user_matters:{firm_id}:{user_id}"
            matters = await self.redis_client.smembers(user_matters_key)
            return set(matters)
    
    async def _get_user_ethical_walls(self, user_id: str, firm_id: str) -> Set[str]:
        """Get ethical wall groups this user belongs to"""
        user_walls_key = f"user_ethical_walls:{firm_id}:{user_id}"
        walls = await self.redis_client.smembers(user_walls_key)
        return set(walls)
    
    async def _check_ethical_wall_compliance(self, user_id: str, firm_id: str, client_id: str) -> bool:
        """Check if user access to client violates ethical walls"""
        # Get user's ethical wall groups
        user_walls = await self._get_user_ethical_walls(user_id, firm_id)
        
        # Check if client is restricted by any of user's ethical walls
        for wall_id in user_walls:
            wall_key = f"ethical_wall:{wall_id}"
            wall_data_json = await self.redis_client.get(wall_key)
            if wall_data_json:
                wall_data = EthicalWallGroup.model_validate_json(wall_data_json)
                if client_id in wall_data.restricted_clients:
                    return False
        
        return True
    
    async def _enforce_concurrent_session_limit(self, user_id: str, firm_id: str, current_session_id: str):
        """Enforce maximum concurrent sessions per user"""
        user_sessions_key = self._get_user_sessions_key(user_id, firm_id)
        session_ids = await self.redis_client.smembers(user_sessions_key)
        
        if len(session_ids) > security_settings.session_config.max_concurrent_sessions:
            # Get session creation times and remove oldest
            sessions_with_times = []
            for session_id in session_ids:
                if session_id == current_session_id:
                    continue
                session = await self.get_session(session_id, firm_id)
                if session:
                    sessions_with_times.append((session_id, session.created_at))
            
            # Sort by creation time and remove oldest
            sessions_with_times.sort(key=lambda x: x[1])
            to_remove = len(sessions_with_times) - security_settings.session_config.max_concurrent_sessions + 1
            
            for session_id, _ in sessions_with_times[:to_remove]:
                await self.invalidate_session(session_id, firm_id, "concurrent_session_limit")
    
    async def _log_session_event(
        self,
        session_id: str,
        user_id: str,
        firm_id: str,
        event_type: str,
        description: str,
        ip_address: str,
        user_agent: str,
        additional_data: Optional[Dict[str, Any]] = None
    ):
        """Log session event for audit trail"""
        event = SessionAuditEvent(
            event_id=secrets.token_urlsafe(16),
            session_id=session_id,
            user_id=user_id,
            firm_id=firm_id,
            event_type=event_type,
            event_description=description,
            timestamp=datetime.now(UTC),
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        # Store in firm-specific audit log
        audit_key = f"session_audit:{firm_id}"
        await self.redis_client.lpush(audit_key, event.model_dump_json())
        
        # Keep last 10k events per firm
        await self.redis_client.ltrim(audit_key, 0, 9999)
        
        # Set expiration based on compliance requirements
        retention_seconds = int(timedelta(days=security_settings.audit_config.log_retention_days).total_seconds())
        await self.redis_client.expire(audit_key, retention_seconds)
        
        logger.info(f"Session event logged: {event_type} for user {user_id} in firm {firm_id}")
        
        if additional_data:
            logger.debug(f"Additional data: {additional_data}")
    
    async def _log_data_access(
        self,
        session_id: str,
        user_id: str,
        firm_id: str,
        event_type: str,
        description: str,
        client_ids: Set[str],
        matter_ids: Set[str],
        operation: str
    ):
        """Log data access for compliance"""
        session = await self.get_session(session_id, firm_id)
        if not session:
            return
        
        event = SessionAuditEvent(
            event_id=secrets.token_urlsafe(16),
            session_id=session_id,
            user_id=user_id,
            firm_id=firm_id,
            event_type=event_type,
            event_description=description,
            timestamp=datetime.now(UTC),
            ip_address=session.ip_address,
            user_agent=session.user_agent,
            accessed_client_ids=client_ids,
            accessed_matter_ids=matter_ids,
            data_classification="confidential",
            confidentiality_level=session.confidentiality_clearance
        )
        
        # Store in compliance audit log
        compliance_key = f"data_access_audit:{firm_id}"
        await self.redis_client.lpush(compliance_key, event.model_dump_json())
        await self.redis_client.ltrim(compliance_key, 0, 49999)  # Keep last 50k events
        
        # Long-term retention for compliance
        retention_seconds = int(timedelta(days=security_settings.audit_config.log_retention_days).total_seconds())
        await self.redis_client.expire(compliance_key, retention_seconds)
    
    async def _log_access_denial(
        self,
        session_id: str,
        user_id: str,
        firm_id: str,
        event_type: str,
        description: str,
        additional_data: Dict[str, Any]
    ):
        """Log access denials for security monitoring"""
        await self._log_session_event(
            session_id, user_id, firm_id,
            event_type, description,
            "unknown", "unknown",  # IP/UA will be filled from session if available
            additional_data
        )
        
        # Also log to security monitoring
        security_event = {
            "timestamp": datetime.now(UTC).isoformat(),
            "event_type": event_type,
            "user_id": user_id,
            "firm_id": firm_id,
            "session_id": session_id,
            "description": description,
            "additional_data": additional_data,
            "severity": "warning"
        }
        
        security_key = f"security_events:{firm_id}"
        await self.redis_client.lpush(security_key, json.dumps(security_event))
        await self.redis_client.ltrim(security_key, 0, 9999)
        await self.redis_client.expire(security_key, 86400 * 30)  # 30 days
    
    async def close(self):
        """Close Redis connections"""
        if self.redis_client:
            await self.redis_client.aclose()


# Global enterprise session manager instance
enterprise_session_manager = EnterpriseSessionManager()