"""Session cleanup service for automated maintenance."""

import asyncio
import logging
from datetime import UTC, datetime

from .session_manager import session_manager

logger = logging.getLogger(__name__)


class SessionCleanupService:
    """Service for cleaning up expired sessions and maintaining session health."""

    def __init__(self, cleanup_interval: int = 300):  # 5 minutes
        self.cleanup_interval = cleanup_interval
        self.is_running = False
        self.cleanup_task = None

    async def start(self):
        """Start the cleanup service."""
        if self.is_running:
            logger.warning("Session cleanup service is already running")
            return

        self.is_running = True
        self.cleanup_task = asyncio.create_task(self._cleanup_loop())
        logger.info("Session cleanup service started")

    async def stop(self):
        """Stop the cleanup service."""
        if not self.is_running:
            return

        self.is_running = False
        if self.cleanup_task:
            self.cleanup_task.cancel()
            try:
                await self.cleanup_task
            except asyncio.CancelledError:
                pass

        logger.info("Session cleanup service stopped")

    async def _cleanup_loop(self):
        """Main cleanup loop."""
        while self.is_running:
            try:
                await self._perform_cleanup()
                await asyncio.sleep(self.cleanup_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in session cleanup: {e}")
                # Wait a bit before retrying
                await asyncio.sleep(min(60, self.cleanup_interval))

    async def _perform_cleanup(self):
        """Perform cleanup operations."""
        logger.debug("Starting session cleanup")

        # Clean expired sessions
        cleaned_sessions = await session_manager.cleanup_expired_sessions()
        
        if cleaned_sessions > 0:
            logger.info(f"Cleaned up {cleaned_sessions} expired sessions")

        # Clean up old security events (keep only last 1000)
        redis_client = await session_manager.get_redis_client()
        await redis_client.ltrim("security_events", 0, 999)

        # Clean up old API logs (keep only last 10000)
        await redis_client.ltrim("api_usage_logs", 0, 9999)
        await redis_client.ltrim("api_error_logs", 0, 999)

        logger.debug("Session cleanup completed")

    async def get_cleanup_stats(self) -> dict:
        """Get cleanup statistics."""
        redis_client = await session_manager.get_redis_client()
        
        # Count various data structures
        session_keys = await redis_client.keys("session:*")
        user_session_keys = await redis_client.keys("user_sessions:*")
        api_key_keys = await redis_client.keys("api_key:*")
        
        # Get log counts
        security_events_count = await redis_client.llen("security_events")
        api_logs_count = await redis_client.llen("api_usage_logs")
        error_logs_count = await redis_client.llen("api_error_logs")

        return {
            "timestamp": datetime.now(UTC).isoformat(),
            "active_sessions": len(session_keys),
            "users_with_sessions": len(user_session_keys),
            "api_keys": len(api_key_keys),
            "security_events": security_events_count,
            "api_usage_logs": api_logs_count,
            "error_logs": error_logs_count,
            "cleanup_interval": self.cleanup_interval,
            "is_running": self.is_running,
        }


# Global cleanup service instance
session_cleanup_service = SessionCleanupService()