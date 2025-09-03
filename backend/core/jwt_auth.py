"""Enterprise JWT Authentication System for Law Firm Marketing Platform.

Comprehensive authentication with refresh tokens, role-based access, and audit logging.
"""

import json
import secrets
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any, List, Optional, Tuple

import jwt
import redis.asyncio as redis
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException, Request, status
from loguru import logger
from passlib.context import CryptContext
from pydantic import BaseModel, ConfigDict, EmailStr, Field

from .security_config import security_settings


class TokenType(str, Enum):
    """Token type constants."""

    ACCESS = "access"
    REFRESH = "refresh"
    PASSWORD_RESET = "password_reset"
    EMAIL_VERIFICATION = "email_verification"


class UserRole(str, Enum):
    """User role constants for law firms."""

    SUPER_ADMIN = "super_admin"
    FIRM_ADMIN = "firm_admin"
    ATTORNEY = "attorney"
    PARALEGAL = "paralegal"
    LEGAL_ASSISTANT = "legal_assistant"
    CLIENT = "client"
    BILLING_ADMIN = "billing_admin"
    IT_ADMIN = "it_admin"
    COMPLIANCE_OFFICER = "compliance_officer"


class Permission(str, Enum):
    """Granular permission constants."""

    # Client data permissions
    VIEW_CLIENT_DATA = "view_client_data"
    MODIFY_CLIENT_DATA = "modify_client_data"
    DELETE_CLIENT_DATA = "delete_client_data"
    EXPORT_CLIENT_DATA = "export_client_data"

    # Case management permissions
    VIEW_CASES = "view_cases"
    CREATE_CASES = "create_cases"
    MODIFY_CASES = "modify_cases"
    DELETE_CASES = "delete_cases"

    # Billing permissions
    VIEW_BILLING = "view_billing"
    MODIFY_BILLING = "modify_billing"
    PROCESS_PAYMENTS = "process_payments"

    # Marketing permissions
    VIEW_CAMPAIGNS = "view_campaigns"
    CREATE_CAMPAIGNS = "create_campaigns"
    MODIFY_CAMPAIGNS = "modify_campaigns"
    DELETE_CAMPAIGNS = "delete_campaigns"
    LAUNCH_CAMPAIGNS = "launch_campaigns"

    # Administrative permissions
    MANAGE_USERS = "manage_users"
    VIEW_AUDIT_LOGS = "view_audit_logs"
    SYSTEM_CONFIGURATION = "system_configuration"

    # Compliance permissions
    DATA_RETENTION_MANAGEMENT = "data_retention_management"
    COMPLIANCE_REPORTING = "compliance_reporting"
    ETHICAL_WALL_MANAGEMENT = "ethical_wall_management"


class TokenPayload(BaseModel):
    """JWT token payload structure."""

    model_config = ConfigDict(
        use_enum_values=True,
        json_encoders={UserRole: lambda v: v.value, Permission: lambda v: v.value},
    )

    sub: str  # Subject (user ID)
    email: EmailStr
    roles: list[UserRole]
    permissions: list[Permission]
    firm_id: str
    session_id: str
    token_type: TokenType
    iat: int  # Issued at
    exp: int  # Expiration
    jti: str  # JWT ID (unique token identifier)

    # Law firm specific claims
    attorney_bar_number: str | None = None
    practice_areas: list[str] = Field(default_factory=list)
    client_access_list: List[str] = Field(
        default_factory=list
    )  # Clients this user can access
    ethical_wall_groups: list[str] = Field(
        default_factory=list,
    )  # Ethical wall isolation

    # Security claims
    device_fingerprint: str | None = None
    ip_address: str | None = None
    mfa_verified: bool = False
    last_password_change: Optional[datetime] = None


class RefreshTokenData(BaseModel):
    """Refresh token storage data."""

    user_id: str
    firm_id: str
    session_id: str
    device_fingerprint: str
    ip_address: str
    created_at: datetime
    expires_at: datetime
    last_used: datetime
    is_active: bool = True
    revoked_at: datetime | None = None
    revoked_reason: str | None = None


class EnterpriseJWTAuth:
    """Enterprise-grade JWT authentication system."""

    def __init__(self):
        self.pwd_context = CryptContext(
            schemes=["argon2", "bcrypt"],
            deprecated="auto",
            argon2__memory_cost=65536,  # 64 MB
            argon2__time_cost=3,  # 3 iterations
            argon2__parallelism=1,  # 1 thread
        )
        self.redis_client: redis.Redis | None = None
        self.private_key: rsa.RSAPrivateKey | None = None
        self.public_key: Optional[rsa.RSAPublicKey] = None
        self._initialized = False

        # Role-based permissions mapping
        self.role_permissions = self._initialize_role_permissions()

    async def initialize(self):
        """Initialize the authentication system."""
        if self._initialized:
            return

        try:
            # Initialize Redis connection
            await self._initialize_redis()

            # Initialize cryptographic keys
            await self._initialize_keys()

            self._initialized = True
            logger.info("Enterprise JWT authentication system initialized")

        except Exception as e:
            logger.error(f"Failed to initialize JWT auth system: {e}")
            raise

    async def _initialize_redis(self):
        """Initialize Redis connection for token storage."""
        self.redis_client = redis.from_url(
            security_settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
            max_connections=20,
            retry_on_timeout=True,
            socket_connect_timeout=5,
            health_check_interval=30,
        )

        # Test connection
        await self.redis_client.ping()
        logger.info("Redis connection established for JWT auth")

    async def _initialize_keys(self):
        """Initialize or load cryptographic keys."""
        try:
            # Try to load existing keys from Redis
            private_key_pem = await self.redis_client.get("jwt:private_key")
            public_key_pem = await self.redis_client.get("jwt:public_key")

            if private_key_pem and public_key_pem:
                self.private_key = serialization.load_pem_private_key(
                    private_key_pem.encode(),
                    password=None,
                )
                self.public_key = serialization.load_pem_public_key(
                    public_key_pem.encode(),
                )
                logger.info("Loaded existing JWT keys")
            else:
                # Generate new keys
                await self._generate_new_keys()

        except Exception as e:
            logger.warning(f"Key loading failed, generating new keys: {e}")
            await self._generate_new_keys()

    async def _generate_new_keys(self):
        """Generate new RSA key pair for JWT signing."""
        # Generate private key
        self.private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,  # 2048-bit RSA key
        )

        # Get public key
        self.public_key = self.private_key.public_key()

        # Serialize keys
        private_pem = self.private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )

        public_pem = self.public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )

        # Store in Redis
        await self.redis_client.setex(
            "jwt:private_key",
            int(timedelta(days=90).total_seconds()),
            private_pem.decode(),
        )
        await self.redis_client.setex(
            "jwt:public_key",
            int(timedelta(days=90).total_seconds()),
            public_pem.decode(),
        )

        logger.info("Generated new JWT RSA key pair")

    def _initialize_role_permissions(self) -> dict[UserRole, list[Permission]]:
        """Initialize role-based permission mapping"""
        return {
            UserRole.SUPER_ADMIN: [
                Permission.VIEW_CLIENT_DATA,
                Permission.MODIFY_CLIENT_DATA,
                Permission.DELETE_CLIENT_DATA,
                Permission.EXPORT_CLIENT_DATA,
                Permission.VIEW_CASES,
                Permission.CREATE_CASES,
                Permission.MODIFY_CASES,
                Permission.DELETE_CASES,
                Permission.VIEW_BILLING,
                Permission.MODIFY_BILLING,
                Permission.PROCESS_PAYMENTS,
                Permission.VIEW_CAMPAIGNS,
                Permission.CREATE_CAMPAIGNS,
                Permission.MODIFY_CAMPAIGNS,
                Permission.DELETE_CAMPAIGNS,
                Permission.LAUNCH_CAMPAIGNS,
                Permission.MANAGE_USERS,
                Permission.VIEW_AUDIT_LOGS,
                Permission.SYSTEM_CONFIGURATION,
                Permission.DATA_RETENTION_MANAGEMENT,
                Permission.COMPLIANCE_REPORTING,
                Permission.ETHICAL_WALL_MANAGEMENT,
            ],
            UserRole.FIRM_ADMIN: [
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
            ],
            UserRole.ATTORNEY: [
                Permission.VIEW_CLIENT_DATA,
                Permission.MODIFY_CLIENT_DATA,
                Permission.VIEW_CASES,
                Permission.CREATE_CASES,
                Permission.MODIFY_CASES,
                Permission.VIEW_BILLING,
                Permission.VIEW_CAMPAIGNS,
                Permission.CREATE_CAMPAIGNS,
                Permission.MODIFY_CAMPAIGNS,
            ],
            UserRole.PARALEGAL: [
                Permission.VIEW_CLIENT_DATA,
                Permission.MODIFY_CLIENT_DATA,
                Permission.VIEW_CASES,
                Permission.MODIFY_CASES,
                Permission.VIEW_BILLING,
                Permission.VIEW_CAMPAIGNS,
            ],
            UserRole.LEGAL_ASSISTANT: [
                Permission.VIEW_CLIENT_DATA,
                Permission.VIEW_CASES,
                Permission.VIEW_BILLING,
                Permission.VIEW_CAMPAIGNS,
            ],
            UserRole.CLIENT: [
                Permission.VIEW_CAMPAIGNS,  # Clients can only view their own campaigns
            ],
            UserRole.BILLING_ADMIN: [
                Permission.VIEW_CLIENT_DATA,
                Permission.VIEW_BILLING,
                Permission.MODIFY_BILLING,
                Permission.PROCESS_PAYMENTS,
            ],
            UserRole.IT_ADMIN: [
                Permission.MANAGE_USERS,
                Permission.VIEW_AUDIT_LOGS,
                Permission.SYSTEM_CONFIGURATION,
            ],
            UserRole.COMPLIANCE_OFFICER: [
                Permission.VIEW_CLIENT_DATA,
                Permission.VIEW_AUDIT_LOGS,
                Permission.DATA_RETENTION_MANAGEMENT,
                Permission.COMPLIANCE_REPORTING,
                Permission.ETHICAL_WALL_MANAGEMENT,
            ],
        }

    async def create_tokens(
        self,
        user_id: str,
        email: str,
        roles: list[UserRole],
        firm_id: str,
        request: Request,
        attorney_bar_number: str | None = None,
        practice_areas: List[str] | None = None,
        client_access_list: Optional[List[str]] = None,
        ethical_wall_groups: Optional[List[str]] = None,
    ) -> tuple[str, str, TokenPayload]:
        """Create access and refresh tokens"""
        # Generate unique identifiers
        session_id = secrets.token_urlsafe(32)
        access_jti = secrets.token_urlsafe(16)
        refresh_jti = secrets.token_urlsafe(16)

        # Get permissions based on roles
        permissions = self._get_permissions_for_roles(roles)

        # Extract request information
        ip_address = self._get_client_ip(request)
        device_fingerprint = self._generate_device_fingerprint(request)

        now = datetime.now(UTC)

        # Create access token payload
        access_payload = TokenPayload(
            sub=user_id,
            email=email,
            roles=roles,
            permissions=permissions,
            firm_id=firm_id,
            session_id=session_id,
            token_type=TokenType.ACCESS,
            iat=int(now.timestamp()),
            exp=int(
                (
                    now
                    + timedelta(
                        minutes=security_settings.session_config.access_token_expire_minutes,
                    )
                ).timestamp(),
            ),
            jti=access_jti,
            attorney_bar_number=attorney_bar_number,
            practice_areas=practice_areas or [],
            client_access_list=client_access_list or [],
            ethical_wall_groups=ethical_wall_groups or [],
            device_fingerprint=device_fingerprint,
            ip_address=ip_address,
        )

        # Create refresh token payload
        refresh_payload = TokenPayload(
            sub=user_id,
            email=email,
            roles=roles,
            permissions=[],  # Refresh tokens don't need permissions
            firm_id=firm_id,
            session_id=session_id,
            token_type=TokenType.REFRESH,
            iat=int(now.timestamp()),
            exp=int(
                (
                    now
                    + timedelta(
                        days=security_settings.session_config.refresh_token_expire_days,
                    )
                ).timestamp(),
            ),
            jti=refresh_jti,
            device_fingerprint=device_fingerprint,
            ip_address=ip_address,
        )

        # Sign tokens
        access_token = jwt.encode(
            access_payload.model_dump(exclude_none=True, by_alias=True),
            self.private_key,
            algorithm="RS256",
            headers={"typ": "JWT", "alg": "RS256"},
        )

        refresh_token = jwt.encode(
            refresh_payload.model_dump(exclude_none=True, by_alias=True),
            self.private_key,
            algorithm="RS256",
            headers={"typ": "JWT", "alg": "RS256"},
        )

        # Store refresh token metadata
        refresh_data = RefreshTokenData(
            user_id=user_id,
            firm_id=firm_id,
            session_id=session_id,
            device_fingerprint=device_fingerprint,
            ip_address=ip_address,
            created_at=now,
            expires_at=now
            + timedelta(
                days=security_settings.session_config.refresh_token_expire_days,
            ),
            last_used=now,
        )

        await self._store_refresh_token(refresh_jti, refresh_data)

        # Log token creation
        await self._log_auth_event(
            "token_created",
            user_id,
            {
                "session_id": session_id,
                "roles": roles,
                "ip_address": ip_address,
                "device_fingerprint": device_fingerprint[:16],  # Truncate for logging
            },
        )

        return access_token, refresh_token, access_payload

    async def verify_token(
        self,
        token: str,
        expected_type: TokenType = TokenType.ACCESS,
    ) -> TokenPayload:
        """Verify and decode JWT token."""
        try:
            # Decode token
            payload_dict = jwt.decode(
                token,
                self.public_key,
                algorithms=["RS256"],
                options={"verify_exp": True, "verify_iat": True},
            )

            # Convert to TokenPayload
            payload = TokenPayload(**payload_dict)

            # Verify token type
            if payload.token_type != expected_type:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail=f"Invalid token type. Expected {expected_type}",
                )

            # Additional validations for refresh tokens
            if expected_type == TokenType.REFRESH:
                await self._verify_refresh_token(payload.jti)

            return payload

        except jwt.ExpiredSignatureError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has expired",
            )
        except jwt.InvalidTokenError as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Invalid token: {e!s}",
            )
        except Exception as e:
            logger.error(f"Token verification error: {e}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token verification failed",
            )

    async def refresh_access_token(
        self,
        refresh_token: str,
        request: Request,
    ) -> tuple[str, TokenPayload]:
        """Create new access token using refresh token"""

        # Verify refresh token
        refresh_payload = await self.verify_token(refresh_token, TokenType.REFRESH)

        # Validate device fingerprint and IP
        current_ip = self._get_client_ip(request)
        current_fingerprint = self._generate_device_fingerprint(request)

        if (
            refresh_payload.device_fingerprint != current_fingerprint
            or refresh_payload.ip_address != current_ip
        ):
            await self._log_auth_event(
                "suspicious_refresh_attempt",
                refresh_payload.sub,
                {
                    "session_id": refresh_payload.session_id,
                    "original_ip": refresh_payload.ip_address,
                    "current_ip": current_ip,
                    "original_fingerprint": refresh_payload.device_fingerprint[:16],
                    "current_fingerprint": current_fingerprint[:16],
                },
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token security validation failed",
            )

        # Update refresh token last used time
        await self._update_refresh_token_usage(refresh_payload.jti)

        # Create new access token
        now = datetime.now(UTC)
        new_access_jti = secrets.token_urlsafe(16)

        # Get fresh user data (roles might have changed)
        # In production, you'd fetch from database
        permissions = self._get_permissions_for_roles(refresh_payload.roles)

        new_access_payload = TokenPayload(
            sub=refresh_payload.sub,
            email=refresh_payload.email,
            roles=refresh_payload.roles,
            permissions=permissions,
            firm_id=refresh_payload.firm_id,
            session_id=refresh_payload.session_id,
            token_type=TokenType.ACCESS,
            iat=int(now.timestamp()),
            exp=int(
                (
                    now
                    + timedelta(
                        minutes=security_settings.session_config.access_token_expire_minutes,
                    )
                ).timestamp(),
            ),
            jti=new_access_jti,
            device_fingerprint=current_fingerprint,
            ip_address=current_ip,
        )

        new_access_token = jwt.encode(
            new_access_payload.model_dump(exclude_none=True, by_alias=True),
            self.private_key,
            algorithm="RS256",
        )

        # Log token refresh
        await self._log_auth_event(
            "token_refreshed",
            refresh_payload.sub,
            {
                "session_id": refresh_payload.session_id,
                "new_access_jti": new_access_jti,
            },
        )

        return new_access_token, new_access_payload

    async def revoke_token(
        self,
        token_jti: str,
        user_id: str,
        reason: str = "user_logout",
    ):
        """Revoke a specific token"""
        # Add to revocation list
        revocation_key = f"jwt:revoked:{token_jti}"
        await self.redis_client.setex(
            revocation_key,
            int(
                timedelta(
                    days=security_settings.session_config.refresh_token_expire_days,
                ).total_seconds(),
            ),
            json.dumps(
                {
                    "revoked_at": datetime.now(UTC).isoformat(),
                    "reason": reason,
                    "user_id": user_id,
                },
            ),
        )

        # If it's a refresh token, mark it as revoked
        refresh_key = f"jwt:refresh:{token_jti}"
        if await self.redis_client.exists(refresh_key):
            refresh_data_json = await self.redis_client.get(refresh_key)
            if refresh_data_json:
                refresh_data = RefreshTokenData.model_validate_json(refresh_data_json)
                refresh_data.is_active = False
                refresh_data.revoked_at = datetime.now(UTC)
                refresh_data.revoked_reason = reason

                await self.redis_client.setex(
                    refresh_key,
                    int(
                        timedelta(
                            days=security_settings.session_config.refresh_token_expire_days,
                        ).total_seconds(),
                    ),
                    refresh_data.model_dump_json(),
                )

        await self._log_auth_event(
            "token_revoked",
            user_id,
            {"token_jti": token_jti, "reason": reason},
        )

    async def revoke_all_user_tokens(
        self,
        user_id: str,
        reason: str = "security_action",
    ):
        """Revoke all tokens for a specific user"""
        # Get all refresh tokens for user
        pattern = "jwt:refresh:*"
        keys = await self.redis_client.keys(pattern)

        revoked_count = 0
        for key in keys:
            token_data_json = await self.redis_client.get(key)
            if token_data_json:
                token_data = RefreshTokenData.model_validate_json(token_data_json)
                if token_data.user_id == user_id and token_data.is_active:
                    jti = key.split(":")[-1]
                    await self.revoke_token(jti, user_id, reason)
                    revoked_count += 1

        await self._log_auth_event(
            "all_tokens_revoked",
            user_id,
            {"revoked_count": revoked_count, "reason": reason},
        )

        return revoked_count

    def _get_permissions_for_roles(self, roles: list[UserRole]) -> list[Permission]:
        """Get combined permissions for multiple roles"""
        all_permissions = set()
        for role in roles:
            role_permissions = self.role_permissions.get(role, [])
            all_permissions.update(role_permissions)
        return list(all_permissions)

    def _get_client_ip(self, request: Request) -> str:
        """Extract client IP from request."""
        # Check X-Forwarded-For header first
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()

        # Check X-Real-IP header
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip

        # Fallback to client host
        return getattr(request.client, "host", "unknown")

    def _generate_device_fingerprint(self, request: Request) -> str:
        """Generate device fingerprint from request headers."""
        import hashlib

        # Combine various headers to create a fingerprint
        fingerprint_data = [
            request.headers.get("user-agent", ""),
            request.headers.get("accept-language", ""),
            request.headers.get("accept-encoding", ""),
            request.headers.get("sec-ch-ua", ""),
            request.headers.get("sec-ch-ua-platform", ""),
        ]

        combined = "|".join(fingerprint_data)
        return hashlib.sha256(combined.encode()).hexdigest()

    async def _store_refresh_token(self, jti: str, token_data: RefreshTokenData):
        """Store refresh token metadata in Redis."""
        key = f"jwt:refresh:{jti}"
        await self.redis_client.setex(
            key,
            int(
                timedelta(
                    days=security_settings.session_config.refresh_token_expire_days,
                ).total_seconds(),
            ),
            token_data.model_dump_json(),
        )

    async def _verify_refresh_token(self, jti: str):
        """Verify refresh token is still valid."""
        # Check if token is revoked
        revocation_key = f"jwt:revoked:{jti}"
        if await self.redis_client.exists(revocation_key):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has been revoked",
            )

        # Check refresh token metadata
        refresh_key = f"jwt:refresh:{jti}"
        token_data_json = await self.redis_client.get(refresh_key)
        if not token_data_json:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token not found",
            )

        token_data = RefreshTokenData.model_validate_json(token_data_json)
        if not token_data.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token is inactive",
            )

    async def _update_refresh_token_usage(self, jti: str):
        """Update refresh token last used timestamp."""
        refresh_key = f"jwt:refresh:{jti}"
        token_data_json = await self.redis_client.get(refresh_key)
        if token_data_json:
            token_data = RefreshTokenData.model_validate_json(token_data_json)
            token_data.last_used = datetime.now(UTC)

            await self.redis_client.setex(
                refresh_key,
                int(
                    timedelta(
                        days=security_settings.session_config.refresh_token_expire_days,
                    ).total_seconds(),
                ),
                token_data.model_dump_json(),
            )

    async def _log_auth_event(
        self,
        event_type: str,
        user_id: str,
        details: dict[str, Any],
    ):
        """Log authentication events for audit trail"""
        event = {
            "timestamp": datetime.now(UTC).isoformat(),
            "event_type": event_type,
            "user_id": user_id,
            "details": details,
        }

        # Store in audit log
        await self.redis_client.lpush("auth_events", json.dumps(event))
        await self.redis_client.ltrim("auth_events", 0, 9999)  # Keep last 10k events

        logger.info(f"Auth event: {event_type} for user {user_id}")

    def hash_password(self, password: str) -> str:
        """Hash password using secure algorithm."""
        return self.pwd_context.hash(password)

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify password against hash."""
        return self.pwd_context.verify(plain_password, hashed_password)

    async def close(self):
        """Close Redis connections."""
        if self.redis_client:
            await self.redis_client.aclose()


# Global JWT authentication instance
jwt_auth = EnterpriseJWTAuth()
