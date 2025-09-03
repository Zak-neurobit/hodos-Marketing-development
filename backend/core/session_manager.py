"""Secure session management using Redis with comprehensive security features."""

import json
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any, Optional

try:
    import redis.asyncio as redis
except ImportError:
    import redis
from pydantic import BaseModel

from .config import settings


class SessionData(BaseModel):
    """Session data model."""

    user_id: str
    email: str
    roles: list[str] = []
    created_at: datetime
    last_activity: datetime
    ip_address: str
    user_agent: str
    csrf_token: str
    session_fingerprint: str
    is_active: bool = True


class SecureSessionManager:
    """Redis-based secure session manager with comprehensive security features."""

    def __init__(self) -> None:
        self.redis_client: redis.Redis | None = None
        self.session_timeout = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        self.max_concurrent_sessions = 5

    async def get_redis_client(self) -> redis.Redis:
        """Get Redis client with connection pooling."""
        if not self.redis_client:
            self.redis_client = redis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True,
                max_connections=20,
                retry_on_timeout=True,
            )
        return self.redis_client

    def _generate_session_id(self) -> str:
        """Generate cryptographically secure session ID."""
        return secrets.token_urlsafe(32)

    def _generate_csrf_token(self) -> str:
        """Generate CSRF token."""
        return secrets.token_urlsafe(32)

    def _generate_session_fingerprint(self, user_agent: str, ip_address: str) -> str:
        """Generate session fingerprint for additional security."""
        import hashlib

        data = f"{user_agent}:{ip_address}:{secrets.token_hex(16)}"
        return hashlib.sha256(data.encode()).hexdigest()

    def _get_session_key(self, session_id: str) -> str:
        """Get Redis key for session."""
        return f"session:{session_id}"

    def _get_user_sessions_key(self, user_id: str) -> str:
        """Get Redis key for user's active sessions."""
        return f"user_sessions:{user_id}"

    async def create_session(
        self,
        user_id: str,
        email: str,
        roles: list[str],
        ip_address: str,
        user_agent: str,
    ) -> tuple[str, SessionData]:
        """Create new session with security controls."""
        redis_client = await self.get_redis_client()

        # Generate session ID and tokens
        session_id = self._generate_session_id()
        csrf_token = self._generate_csrf_token()
        fingerprint = self._generate_session_fingerprint(user_agent, ip_address)

        now = datetime.now(UTC)

        # Create session data
        session_data = SessionData(
            user_id=user_id,
            email=email,
            roles=roles,
            created_at=now,
            last_activity=now,
            ip_address=ip_address,
            user_agent=user_agent,
            csrf_token=csrf_token,
            session_fingerprint=fingerprint,
        )

        # Check concurrent session limit
        await self._enforce_session_limit(user_id, redis_client)

        # Store session
        session_key = self._get_session_key(session_id)
        user_sessions_key = self._get_user_sessions_key(user_id)

        # Use Redis pipeline for atomic operations
        pipe = redis_client.pipeline()

        # Store session data
        pipe.setex(
            session_key,
            int(self.session_timeout.total_seconds()),
            session_data.model_dump_json(),
        )

        # Add to user's session list
        pipe.sadd(user_sessions_key, session_id)
        pipe.expire(user_sessions_key, int(self.session_timeout.total_seconds()))

        await pipe.execute()

        return session_id, session_data

    async def get_session(self, session_id: str) -> SessionData | None:
        """Get session data if valid."""
        if not session_id:
            return None

        redis_client = await self.get_redis_client()
        session_key = self._get_session_key(session_id)

        session_json = await redis_client.get(session_key)
        if not session_json:
            return None

        try:
            return SessionData.model_validate_json(session_json)
        except Exception:
            # Invalid session data, clean up
            await redis_client.delete(session_key)
            return None

    async def validate_session(
        self,
        session_id: str,
        ip_address: str,
        user_agent: str,
    ) -> SessionData | None:
        """Validate session with security checks"""
        session = await self.get_session(session_id)
        if not session:
            return None

        # Check if session is active
        if not session.is_active:
            await self.invalidate_session(session_id)
            return None

        # Validate session fingerprint (optional - can be strict or lenient)
        # For now, we just validate IP address but allow user agent changes

        # For now, we'll do IP validation but allow user agent changes
        # This can be made stricter based on security requirements
        if session.ip_address != ip_address:
            # Log potential session hijacking attempt
            await self._log_security_event(
                "session_ip_mismatch",
                session_id,
                {"original_ip": session.ip_address, "current_ip": ip_address},
            )
            # Optionally invalidate session on IP mismatch

        return session

    async def refresh_session(
        self,
        session_id: str,
        ip_address: str,
        user_agent: str,
    ) -> SessionData | None:
        """Refresh session activity and extend timeout"""
        session = await self.validate_session(session_id, ip_address, user_agent)
        if not session:
            return None

        redis_client = await self.get_redis_client()

        # Update last activity
        session.last_activity = datetime.now(UTC)

        # Store updated session
        session_key = self._get_session_key(session_id)
        await redis_client.setex(
            session_key,
            int(self.session_timeout.total_seconds()),
            session.model_dump_json(),
        )

        return session

    async def invalidate_session(self, session_id: str) -> bool:
        """Invalidate specific session."""
        if not session_id:
            return False

        redis_client = await self.get_redis_client()

        # Get session to find user_id
        session = await self.get_session(session_id)
        if session:
            # Remove from user's session list
            user_sessions_key = self._get_user_sessions_key(session.user_id)
            await redis_client.srem(user_sessions_key, session_id)

        # Delete session
        session_key = self._get_session_key(session_id)
        deleted = await redis_client.delete(session_key)

        return deleted > 0

    async def invalidate_user_sessions(
        self,
        user_id: str,
        except_session: str | None = None,
    ) -> int:
        """Invalidate all sessions for a user"""
        redis_client = await self.get_redis_client()
        user_sessions_key = self._get_user_sessions_key(user_id)

        # Get all user sessions
        session_ids = await redis_client.smembers(user_sessions_key)

        if not session_ids:
            return 0

        # Filter out the exception session
        if except_session:
            session_ids = [sid for sid in session_ids if sid != except_session]

        if not session_ids:
            return 0

        # Delete sessions
        pipe = redis_client.pipeline()
        for session_id in session_ids:
            session_key = self._get_session_key(session_id)
            pipe.delete(session_key)
            pipe.srem(user_sessions_key, session_id)

        results = await pipe.execute()
        return sum(
            1 for result in results[::2] if result > 0
        )  # Count successful deletions

    async def get_user_sessions(self, user_id: str) -> list[SessionData]:
        """Get all active sessions for a user."""
        redis_client = await self.get_redis_client()
        user_sessions_key = self._get_user_sessions_key(user_id)

        session_ids = await redis_client.smembers(user_sessions_key)

        sessions = []
        for session_id in session_ids:
            session = await self.get_session(session_id)
            if session:
                sessions.append(session)
            else:
                # Clean up invalid session ID
                await redis_client.srem(user_sessions_key, session_id)

        return sessions

    async def _enforce_session_limit(
        self,
        user_id: str,
        redis_client: redis.Redis,
    ) -> None:
        """Enforce maximum concurrent sessions per user."""
        user_sessions_key = self._get_user_sessions_key(user_id)
        session_ids = await redis_client.smembers(user_sessions_key)

        if len(session_ids) >= self.max_concurrent_sessions:
            # Remove oldest sessions
            sessions_with_times = []
            for session_id in session_ids:
                session = await self.get_session(session_id)
                if session:
                    sessions_with_times.append((session_id, session.created_at))
                else:
                    # Clean up invalid session
                    await redis_client.srem(user_sessions_key, session_id)

            # Sort by creation time and remove oldest
            sessions_with_times.sort(key=lambda x: x[1])
            to_remove = len(sessions_with_times) - self.max_concurrent_sessions + 1

            for session_id, _ in sessions_with_times[:to_remove]:
                await self.invalidate_session(session_id)

    async def _log_security_event(
        self,
        event_type: str,
        session_id: str,
        details: dict[str, Any],
    ) -> None:
        """Log security events for monitoring"""
        # In a production system, this would integrate with your logging/monitoring system
        event = {
            "timestamp": datetime.now(UTC).isoformat(),
            "event_type": event_type,
            "session_id": session_id,
            "details": details,
        }

        redis_client = await self.get_redis_client()
        await redis_client.lpush("security_events", json.dumps(event))
        # Keep only last 1000 events
        await redis_client.ltrim("security_events", 0, 999)

    async def cleanup_expired_sessions(self) -> int:
        """Clean up expired sessions (should be run periodically)."""
        redis_client = await self.get_redis_client()

        # Get all session keys
        pattern = "session:*"
        keys = await redis_client.keys(pattern)

        cleaned = 0
        for key in keys:
            ttl = await redis_client.ttl(key)
            if ttl <= 0:  # Expired or no expiration set
                await redis_client.delete(key)
                cleaned += 1

        return cleaned

    async def get_session_stats(self, user_id: str | None = None) -> dict[str, Any]:
        """Get session statistics."""
        redis_client = await self.get_redis_client()

        if user_id:
            user_sessions = await self.get_user_sessions(user_id)
            return {
                "user_id": user_id,
                "active_sessions": len(user_sessions),
                "sessions": [
                    {
                        "created_at": session.created_at.isoformat(),
                        "last_activity": session.last_activity.isoformat(),
                        "ip_address": session.ip_address,
                        "user_agent": session.user_agent[:100] + "..."
                        if len(session.user_agent) > 100
                        else session.user_agent,
                    }
                    for session in user_sessions
                ],
            }
        else:
            # Global stats
            session_keys = await redis_client.keys("session:*")
            user_session_keys = await redis_client.keys("user_sessions:*")

            return {
                "total_sessions": len(session_keys),
                "total_users_with_sessions": len(user_session_keys),
                "timestamp": datetime.now(UTC).isoformat(),
            }

    async def close(self) -> None:
        """Close Redis connections."""
        if self.redis_client:
            await self.redis_client.aclose()


# Global session manager instance
session_manager = SecureSessionManager()
