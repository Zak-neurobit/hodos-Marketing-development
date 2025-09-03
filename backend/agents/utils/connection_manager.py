"""Connection Manager - Manages connection pools for external APIs.

This module provides centralized connection management with pooling,
health checks, and automatic cleanup for all marketing platform APIs.
"""

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Any, Dict, List, Optional

# Optional dependencies with fallbacks
try:
    from loguru import logger
except ImportError:
    import logging

    logger = logging.getLogger(__name__)

try:
    import httpx

    HTTPX_AVAILABLE = True
except ImportError:
    HTTPX_AVAILABLE = False
    httpx = None


class ConnectionPool:
    """Individual connection pool for a specific service."""

    def __init__(
        self,
        service_name: str,
        base_url: str,
        max_connections: int = 10,
        max_keepalive: int = 5,
        timeout: float = 30.0,
        verify_ssl: bool = True,
    ):
        """Initialize connection pool.

        Args:
            service_name: Name of the service
            base_url: Base URL for the service
            max_connections: Maximum number of connections
            max_keepalive: Maximum keepalive connections
            timeout: Request timeout in seconds
            verify_ssl: Whether to verify SSL certificates
        """
        self.service_name = service_name
        self.base_url = base_url
        self.max_connections = max_connections
        self.max_keepalive = max_keepalive
        self.timeout = timeout
        self.verify_ssl = verify_ssl

        self.client: Optional[httpx.AsyncClient] = None
        self.created_at = datetime.now(UTC)
        self.last_used = datetime.now(UTC)
        self.request_count = 0
        self.error_count = 0
        self.is_healthy = True

    async def initialize(self) -> bool:
        """Initialize the HTTP client.

        Returns:
            True if initialization successful
        """
        if not HTTPX_AVAILABLE:
            logger.warning(f"httpx not available for {self.service_name}")
            return False

        try:
            limits = httpx.Limits(
                max_connections=self.max_connections,
                max_keepalive_connections=self.max_keepalive,
            )

            self.client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=httpx.Timeout(self.timeout),
                limits=limits,
                verify=self.verify_ssl,
            )

            logger.info(f"Connection pool initialized for {self.service_name}")
            return True

        except Exception as e:
            logger.error(f"Failed to initialize connection pool for {self.service_name}: {e}")
            return False

    async def health_check(self) -> Dict[str, Any]:
        """Perform health check on the connection pool.

        Returns:
            Health check results
        """
        if not self.client:
            return {
                "healthy": False,
                "error": "Client not initialized",
                "service": self.service_name,
            }

        try:
            # Simple health check - HEAD request to base URL
            response = await self.client.head("/", timeout=5.0)
            self.is_healthy = response.status_code < 500

            return {
                "healthy": self.is_healthy,
                "status_code": response.status_code,
                "response_time": response.elapsed.total_seconds(),
                "service": self.service_name,
                "base_url": self.base_url,
            }

        except Exception as e:
            self.is_healthy = False
            return {
                "healthy": False,
                "error": str(e),
                "service": self.service_name,
            }

    async def make_request(
        self,
        method: str,
        endpoint: str,
        headers: Optional[Dict] = None,
        params: Optional[Dict] = None,
        json_data: Optional[Dict] = None,
        data: Optional[Dict] = None,
    ) -> Dict[str, Any]:
        """Make HTTP request using the connection pool.

        Args:
            method: HTTP method
            endpoint: API endpoint
            headers: Request headers
            params: Query parameters
            json_data: JSON request body
            data: Form data

        Returns:
            Response data and metadata
        """
        if not self.client:
            return {
                "success": False,
                "error": "Connection pool not initialized",
                "service": self.service_name,
            }

        try:
            self.last_used = datetime.now(UTC)
            self.request_count += 1

            response = await self.client.request(
                method=method.upper(),
                url=endpoint,
                headers=headers,
                params=params,
                json=json_data,
                data=data,
            )

            # Update health status based on response
            if response.status_code >= 500:
                self.error_count += 1
                self.is_healthy = False
            else:
                self.is_healthy = True

            return {
                "success": response.status_code < 400,
                "status_code": response.status_code,
                "data": response.json() if response.content else {},
                "headers": dict(response.headers),
                "response_time": response.elapsed.total_seconds(),
                "service": self.service_name,
            }

        except Exception as e:
            self.error_count += 1
            self.is_healthy = False
            
            return {
                "success": False,
                "error": str(e),
                "service": self.service_name,
            }

    async def close(self):
        """Close the connection pool."""
        if self.client:
            await self.client.aclose()
            self.client = None
            logger.info(f"Connection pool closed for {self.service_name}")

    def get_stats(self) -> Dict[str, Any]:
        """Get connection pool statistics.

        Returns:
            Pool statistics
        """
        uptime = (datetime.now(UTC) - self.created_at).total_seconds()
        
        return {
            "service_name": self.service_name,
            "base_url": self.base_url,
            "is_healthy": self.is_healthy,
            "uptime_seconds": uptime,
            "request_count": self.request_count,
            "error_count": self.error_count,
            "error_rate": self.error_count / max(self.request_count, 1),
            "last_used": self.last_used.isoformat(),
            "max_connections": self.max_connections,
        }


class ConnectionManager:
    """Central manager for all connection pools."""

    def __init__(self):
        """Initialize connection manager."""
        self.pools: Dict[str, ConnectionPool] = {}
        self.default_config = {
            "max_connections": 10,
            "max_keepalive": 5,
            "timeout": 30.0,
            "verify_ssl": True,
        }

        # Pre-defined service configurations
        self.service_configs = {
            "google_ads": {
                "base_url": "https://googleads.googleapis.com",
                "max_connections": 5,
                "timeout": 60.0,
            },
            "facebook_ads": {
                "base_url": "https://graph.facebook.com",
                "max_connections": 8,
                "timeout": 45.0,
            },
            "ghl": {
                "base_url": "https://services.leadconnectorhq.com",
                "max_connections": 6,
                "timeout": 30.0,
            },
            "linkedin_ads": {
                "base_url": "https://api.linkedin.com",
                "max_connections": 4,
                "timeout": 30.0,
            },
            "twitter_ads": {
                "base_url": "https://ads-api.twitter.com",
                "max_connections": 4,
                "timeout": 30.0,
            },
        }

        logger.info("Connection manager initialized")

    async def get_pool(self, service_name: str) -> Optional[ConnectionPool]:
        """Get or create a connection pool for a service.

        Args:
            service_name: Name of the service

        Returns:
            Connection pool instance
        """
        if service_name in self.pools:
            return self.pools[service_name]

        # Create new pool
        config = {**self.default_config}
        if service_name in self.service_configs:
            config.update(self.service_configs[service_name])
        else:
            logger.warning(f"No pre-defined config for service {service_name}")
            return None

        pool = ConnectionPool(service_name=service_name, **config)
        
        if await pool.initialize():
            self.pools[service_name] = pool
            logger.info(f"Created connection pool for {service_name}")
            return pool
        else:
            logger.error(f"Failed to create connection pool for {service_name}")
            return None

    async def make_request(
        self,
        service_name: str,
        method: str,
        endpoint: str,
        **kwargs,
    ) -> Dict[str, Any]:
        """Make request using managed connection pool.

        Args:
            service_name: Name of the service
            method: HTTP method
            endpoint: API endpoint
            **kwargs: Additional request parameters

        Returns:
            Response data
        """
        pool = await self.get_pool(service_name)
        if not pool:
            return {
                "success": False,
                "error": f"No connection pool available for {service_name}",
            }

        return await pool.make_request(method, endpoint, **kwargs)

    async def health_check_all(self) -> Dict[str, Any]:
        """Perform health check on all connection pools.

        Returns:
            Health check results for all pools
        """
        results = {}
        
        for service_name, pool in self.pools.items():
            results[service_name] = await pool.health_check()

        return {
            "timestamp": datetime.now(UTC).isoformat(),
            "total_pools": len(self.pools),
            "healthy_pools": sum(1 for r in results.values() if r.get("healthy")),
            "results": results,
        }

    async def cleanup_inactive_pools(self, max_idle_hours: int = 2) -> int:
        """Clean up inactive connection pools.

        Args:
            max_idle_hours: Maximum idle time before cleanup

        Returns:
            Number of pools cleaned up
        """
        cutoff_time = datetime.now(UTC) - timedelta(hours=max_idle_hours)
        pools_to_remove = []
        
        for service_name, pool in self.pools.items():
            if pool.last_used < cutoff_time:
                pools_to_remove.append(service_name)

        for service_name in pools_to_remove:
            await self.pools[service_name].close()
            del self.pools[service_name]
            logger.info(f"Cleaned up inactive pool: {service_name}")

        return len(pools_to_remove)

    def get_all_stats(self) -> Dict[str, Any]:
        """Get statistics for all connection pools.

        Returns:
            Statistics for all pools
        """
        return {
            "manager_stats": {
                "total_pools": len(self.pools),
                "active_services": list(self.pools.keys()),
                "timestamp": datetime.now(UTC).isoformat(),
            },
            "pool_stats": {
                name: pool.get_stats() for name, pool in self.pools.items()
            },
        }

    async def close_all(self):
        """Close all connection pools."""
        for service_name, pool in self.pools.items():
            await pool.close()
        
        self.pools.clear()
        logger.info("All connection pools closed")


# Global connection manager instance
connection_manager = ConnectionManager()


async def get_connection_manager() -> ConnectionManager:
    """Get the global connection manager instance.

    Returns:
        Global connection manager
    """
    return connection_manager