"""External API Service with Circuit Breaker Integration.

Provides circuit breaker protection for all external API calls, HTTP clients,
database connections, Redis connections, and webhook calls.
"""

import asyncio
import aiohttp
import aioredis
import httpx
from typing import Any, Dict, Optional, Union, Callable, List
from datetime import datetime, UTC
import json
from contextlib import asynccontextmanager
from dataclasses import dataclass
import ssl

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import QueuePool
from sqlalchemy.exc import SQLAlchemyError

from core.circuit_breaker import (
    CircuitBreaker, 
    CircuitBreakerConfig,
    circuit_breaker_manager,
    CircuitBreakerOpenException,
    CircuitBreakerTimeoutException
)
from core.circuit_config import (
    get_circuit_config,
    get_database_config,
    get_redis_config,
    get_openai_config
)
from core.config import settings
from core.monitoring import logger, monitor_operation, track_api_performance


@dataclass
class APIResponse:
    """Standardized API response wrapper."""
    success: bool
    data: Any = None
    error: Optional[str] = None
    status_code: Optional[int] = None
    response_time: float = 0.0
    circuit_breaker_used: bool = False
    from_cache: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "success": self.success,
            "data": self.data,
            "error": self.error,
            "status_code": self.status_code,
            "response_time": self.response_time,
            "circuit_breaker_used": self.circuit_breaker_used,
            "from_cache": self.from_cache,
        }


class CircuitBreakerHTTPClient:
    """HTTP client with circuit breaker protection."""
    
    def __init__(self, service_name: str, base_url: Optional[str] = None):
        self.service_name = service_name
        self.base_url = base_url
        self.config = get_circuit_config(service_name)
        self.circuit_breaker = circuit_breaker_manager.get_circuit_breaker(
            service_name, self.config
        )
        
        # Create HTTP client with appropriate settings
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(self.config.timeout),
            limits=httpx.Limits(max_keepalive_connections=10, max_connections=100),
        )
        
        logger.info(
            f"Initialized circuit breaker HTTP client for {service_name}",
            extra={"service": service_name, "base_url": base_url}
        )
    
    async def request(
        self,
        method: str,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        params: Optional[Dict[str, Any]] = None,
        json_data: Optional[Dict[str, Any]] = None,
        data: Optional[Union[str, bytes, Dict[str, Any]]] = None,
        **kwargs
    ) -> APIResponse:
        """Make HTTP request with circuit breaker protection."""
        
        # Prepare full URL
        if self.base_url and not url.startswith(('http://', 'https://')):
            url = f"{self.base_url.rstrip('/')}/{url.lstrip('/')}"
        
        async def make_request():
            return await self.client.request(
                method=method,
                url=url,
                headers=headers,
                params=params,
                json=json_data,
                content=data,
                **kwargs
            )
        
        start_time = asyncio.get_event_loop().time()
        
        try:
            # Execute request through circuit breaker
            response = await self.circuit_breaker.call(make_request)
            response_time = asyncio.get_event_loop().time() - start_time
            
            # Track performance
            track_api_performance(
                method=method,
                endpoint=self.service_name,
                duration=response_time,
                status_code=response.status_code
            )
            
            # Check if response indicates an error
            if response.status_code >= 400:
                error_msg = f"HTTP {response.status_code}: {response.text}"
                logger.warning(
                    f"HTTP error from {self.service_name}",
                    extra={
                        "service": self.service_name,
                        "method": method,
                        "url": url,
                        "status_code": response.status_code,
                        "response_time": response_time,
                    }
                )
                
                return APIResponse(
                    success=False,
                    error=error_msg,
                    status_code=response.status_code,
                    response_time=response_time,
                    circuit_breaker_used=True,
                )
            
            # Parse response data
            try:
                if response.headers.get('content-type', '').startswith('application/json'):
                    data = response.json()
                else:
                    data = response.text
            except Exception as e:
                logger.warning(f"Failed to parse response: {e}")
                data = response.text
            
            logger.debug(
                f"Successful API call to {self.service_name}",
                extra={
                    "service": self.service_name,
                    "method": method,
                    "status_code": response.status_code,
                    "response_time": response_time,
                }
            )
            
            return APIResponse(
                success=True,
                data=data,
                status_code=response.status_code,
                response_time=response_time,
                circuit_breaker_used=True,
            )
        
        except CircuitBreakerOpenException as e:
            response_time = asyncio.get_event_loop().time() - start_time
            logger.warning(
                f"Circuit breaker blocked request to {self.service_name}",
                extra={
                    "service": self.service_name,
                    "method": method,
                    "url": url,
                    "error": str(e),
                }
            )
            
            return APIResponse(
                success=False,
                error=f"Service temporarily unavailable: {str(e)}",
                response_time=response_time,
                circuit_breaker_used=True,
            )
        
        except CircuitBreakerTimeoutException as e:
            response_time = asyncio.get_event_loop().time() - start_time
            track_api_performance(
                method=method,
                endpoint=self.service_name,
                duration=response_time,
                status_code=408,
                error_type="timeout"
            )
            
            return APIResponse(
                success=False,
                error=f"Request timeout: {str(e)}",
                status_code=408,
                response_time=response_time,
                circuit_breaker_used=True,
            )
        
        except Exception as e:
            response_time = asyncio.get_event_loop().time() - start_time
            track_api_performance(
                method=method,
                endpoint=self.service_name,
                duration=response_time,
                status_code=500,
                error_type=type(e).__name__
            )
            
            logger.error(
                f"API call failed for {self.service_name}",
                extra={
                    "service": self.service_name,
                    "method": method,
                    "url": url,
                    "error": str(e),
                    "response_time": response_time,
                }
            )
            
            return APIResponse(
                success=False,
                error=f"Request failed: {str(e)}",
                status_code=500,
                response_time=response_time,
                circuit_breaker_used=True,
            )
    
    async def get(self, url: str, **kwargs) -> APIResponse:
        """GET request with circuit breaker."""
        return await self.request("GET", url, **kwargs)
    
    async def post(self, url: str, **kwargs) -> APIResponse:
        """POST request with circuit breaker."""
        return await self.request("POST", url, **kwargs)
    
    async def put(self, url: str, **kwargs) -> APIResponse:
        """PUT request with circuit breaker."""
        return await self.request("PUT", url, **kwargs)
    
    async def delete(self, url: str, **kwargs) -> APIResponse:
        """DELETE request with circuit breaker."""
        return await self.request("DELETE", url, **kwargs)
    
    async def patch(self, url: str, **kwargs) -> APIResponse:
        """PATCH request with circuit breaker."""
        return await self.request("PATCH", url, **kwargs)
    
    def set_health_check(self, health_check_url: str, expected_status: int = 200):
        """Set up health check for the circuit breaker."""
        async def health_check():
            response = await self.client.get(health_check_url)
            if response.status_code != expected_status:
                raise Exception(f"Health check failed: HTTP {response.status_code}")
            return True
        
        self.circuit_breaker.set_health_check(health_check)
    
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get circuit breaker statistics."""
        return self.circuit_breaker.get_stats()


class CircuitBreakerDatabaseConnection:
    """Database connection with circuit breaker protection."""
    
    def __init__(self, connection_name: str = "database_primary"):
        self.connection_name = connection_name
        self.config = get_database_config()
        self.circuit_breaker = circuit_breaker_manager.get_circuit_breaker(
            connection_name, self.config
        )
        
        # Create database engine with circuit breaker settings
        self.engine = create_async_engine(
            settings.DATABASE_URL,
            poolclass=QueuePool,
            pool_size=settings.DATABASE_POOL_SIZE,
            max_overflow=settings.DATABASE_MAX_OVERFLOW,
            pool_timeout=settings.DATABASE_POOL_TIMEOUT,
            pool_recycle=settings.DATABASE_POOL_RECYCLE,
            pool_pre_ping=True,
            echo=False,
        )
        
        # Set up health check
        self.circuit_breaker.set_health_check(self._health_check)
        
        logger.info(
            f"Initialized circuit breaker database connection: {connection_name}",
            extra={"connection": connection_name}
        )
    
    async def _health_check(self):
        """Database health check."""
        async with self.engine.begin() as conn:
            result = await conn.execute(text("SELECT 1"))
            return result.scalar() == 1
    
    @asynccontextmanager
    async def session(self):
        """Get database session with circuit breaker protection."""
        async def get_session():
            return AsyncSession(self.engine, expire_on_commit=False)
        
        try:
            session = await self.circuit_breaker.call(get_session)
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()
                
        except CircuitBreakerOpenException as e:
            logger.error(
                f"Database circuit breaker is open: {self.connection_name}",
                extra={"connection": self.connection_name, "error": str(e)}
            )
            raise
        
        except Exception as e:
            logger.error(
                f"Database session failed: {self.connection_name}",
                extra={"connection": self.connection_name, "error": str(e)}
            )
            raise
    
    async def execute_query(self, query: str, parameters: Optional[Dict] = None):
        """Execute query with circuit breaker protection."""
        async def execute():
            async with self.session() as session:
                result = await session.execute(query, parameters or {})
                return result
        
        return await self.circuit_breaker.call(execute)
    
    async def close(self):
        """Close database engine."""
        await self.engine.dispose()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get circuit breaker statistics."""
        return self.circuit_breaker.get_stats()


class CircuitBreakerRedisConnection:
    """Redis connection with circuit breaker protection."""
    
    def __init__(self, connection_name: str = "redis_cache"):
        self.connection_name = connection_name
        self.config = get_redis_config()
        self.circuit_breaker = circuit_breaker_manager.get_circuit_breaker(
            connection_name, self.config
        )
        
        self.redis_pool = None
        self._initialize_pool()
        
        # Set up health check
        self.circuit_breaker.set_health_check(self._health_check)
        
        logger.info(
            f"Initialized circuit breaker Redis connection: {connection_name}",
            extra={"connection": connection_name}
        )
    
    def _initialize_pool(self):
        """Initialize Redis connection pool."""
        self.redis_pool = aioredis.ConnectionPool.from_url(
            settings.REDIS_URL,
            max_connections=20,
            retry_on_timeout=True,
            socket_keepalive=True,
            socket_keepalive_options={},
            health_check_interval=30,
        )
    
    async def _health_check(self):
        """Redis health check."""
        redis = aioredis.Redis(connection_pool=self.redis_pool)
        result = await redis.ping()
        await redis.close()
        return result
    
    @asynccontextmanager
    async def connection(self):
        """Get Redis connection with circuit breaker protection."""
        async def get_connection():
            return aioredis.Redis(connection_pool=self.redis_pool)
        
        try:
            redis = await self.circuit_breaker.call(get_connection)
            try:
                yield redis
            finally:
                await redis.close()
                
        except CircuitBreakerOpenException as e:
            logger.error(
                f"Redis circuit breaker is open: {self.connection_name}",
                extra={"connection": self.connection_name, "error": str(e)}
            )
            raise
        
        except Exception as e:
            logger.error(
                f"Redis connection failed: {self.connection_name}",
                extra={"connection": self.connection_name, "error": str(e)}
            )
            raise
    
    async def get(self, key: str) -> Optional[str]:
        """Get value with circuit breaker protection."""
        async def redis_get():
            async with self.connection() as redis:
                return await redis.get(key)
        
        try:
            return await self.circuit_breaker.call(redis_get)
        except CircuitBreakerOpenException:
            logger.warning(f"Redis circuit breaker open, cache miss for key: {key}")
            return None
    
    async def set(
        self, 
        key: str, 
        value: str, 
        ex: Optional[int] = None,
        px: Optional[int] = None
    ) -> bool:
        """Set value with circuit breaker protection."""
        async def redis_set():
            async with self.connection() as redis:
                return await redis.set(key, value, ex=ex, px=px)
        
        try:
            return await self.circuit_breaker.call(redis_set)
        except CircuitBreakerOpenException:
            logger.warning(f"Redis circuit breaker open, failed to set key: {key}")
            return False
    
    async def delete(self, *keys) -> int:
        """Delete keys with circuit breaker protection."""
        async def redis_delete():
            async with self.connection() as redis:
                return await redis.delete(*keys)
        
        try:
            return await self.circuit_breaker.call(redis_delete)
        except CircuitBreakerOpenException:
            logger.warning(f"Redis circuit breaker open, failed to delete keys: {keys}")
            return 0
    
    async def exists(self, key: str) -> bool:
        """Check if key exists with circuit breaker protection."""
        async def redis_exists():
            async with self.connection() as redis:
                return await redis.exists(key) > 0
        
        try:
            return await self.circuit_breaker.call(redis_exists)
        except CircuitBreakerOpenException:
            logger.warning(f"Redis circuit breaker open, assuming key does not exist: {key}")
            return False
    
    async def close(self):
        """Close Redis connection pool."""
        if self.redis_pool:
            await self.redis_pool.disconnect()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get circuit breaker statistics."""
        return self.circuit_breaker.get_stats()


class CircuitBreakerWebhookClient:
    """Webhook client with circuit breaker protection."""
    
    def __init__(self, webhook_name: str, webhook_url: str):
        self.webhook_name = webhook_name
        self.webhook_url = webhook_url
        self.config = get_circuit_config("webhook_outbound")
        self.circuit_breaker = circuit_breaker_manager.get_circuit_breaker(
            f"webhook_{webhook_name}", self.config
        )
        
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(self.config.timeout),
        )
        
        logger.info(
            f"Initialized circuit breaker webhook client: {webhook_name}",
            extra={"webhook": webhook_name, "url": webhook_url}
        )
    
    async def send_webhook(
        self,
        payload: Dict[str, Any],
        headers: Optional[Dict[str, str]] = None,
        method: str = "POST"
    ) -> APIResponse:
        """Send webhook with circuit breaker protection."""
        
        default_headers = {
            "Content-Type": "application/json",
            "User-Agent": "HODOS-Marketing/1.0"
        }
        if headers:
            default_headers.update(headers)
        
        async def send_request():
            return await self.client.request(
                method=method,
                url=self.webhook_url,
                json=payload,
                headers=default_headers
            )
        
        start_time = asyncio.get_event_loop().time()
        
        try:
            response = await self.circuit_breaker.call(send_request)
            response_time = asyncio.get_event_loop().time() - start_time
            
            logger.info(
                f"Webhook sent successfully: {self.webhook_name}",
                extra={
                    "webhook": self.webhook_name,
                    "status_code": response.status_code,
                    "response_time": response_time,
                }
            )
            
            return APIResponse(
                success=response.status_code < 400,
                data=response.text,
                status_code=response.status_code,
                response_time=response_time,
                circuit_breaker_used=True,
            )
        
        except CircuitBreakerOpenException as e:
            response_time = asyncio.get_event_loop().time() - start_time
            logger.warning(
                f"Webhook blocked by circuit breaker: {self.webhook_name}",
                extra={"webhook": self.webhook_name, "error": str(e)}
            )
            
            return APIResponse(
                success=False,
                error=f"Webhook temporarily unavailable: {str(e)}",
                response_time=response_time,
                circuit_breaker_used=True,
            )
        
        except Exception as e:
            response_time = asyncio.get_event_loop().time() - start_time
            logger.error(
                f"Webhook failed: {self.webhook_name}",
                extra={
                    "webhook": self.webhook_name,
                    "error": str(e),
                    "response_time": response_time,
                }
            )
            
            return APIResponse(
                success=False,
                error=f"Webhook failed: {str(e)}",
                status_code=500,
                response_time=response_time,
                circuit_breaker_used=True,
            )
    
    async def close(self):
        """Close webhook client."""
        await self.client.aclose()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get circuit breaker statistics."""
        return self.circuit_breaker.get_stats()


class ExternalAPIManager:
    """Manager for all external API connections with circuit breakers."""
    
    def __init__(self):
        self.http_clients: Dict[str, CircuitBreakerHTTPClient] = {}
        self.database_connections: Dict[str, CircuitBreakerDatabaseConnection] = {}
        self.redis_connections: Dict[str, CircuitBreakerRedisConnection] = {}
        self.webhook_clients: Dict[str, CircuitBreakerWebhookClient] = {}
        
        # Initialize default connections
        self._initialize_default_connections()
    
    def _initialize_default_connections(self):
        """Initialize default connections."""
        # Database
        self.database_connections["primary"] = CircuitBreakerDatabaseConnection("database_primary")
        
        # Redis
        self.redis_connections["cache"] = CircuitBreakerRedisConnection("redis_cache")
        
        logger.info("Initialized default external API connections")
    
    def get_http_client(self, service_name: str, base_url: Optional[str] = None) -> CircuitBreakerHTTPClient:
        """Get or create HTTP client with circuit breaker."""
        if service_name not in self.http_clients:
            self.http_clients[service_name] = CircuitBreakerHTTPClient(service_name, base_url)
        return self.http_clients[service_name]
    
    def get_database_connection(self, connection_name: str = "primary") -> CircuitBreakerDatabaseConnection:
        """Get database connection with circuit breaker."""
        if connection_name not in self.database_connections:
            self.database_connections[connection_name] = CircuitBreakerDatabaseConnection(
                f"database_{connection_name}"
            )
        return self.database_connections[connection_name]
    
    def get_redis_connection(self, connection_name: str = "cache") -> CircuitBreakerRedisConnection:
        """Get Redis connection with circuit breaker."""
        if connection_name not in self.redis_connections:
            self.redis_connections[connection_name] = CircuitBreakerRedisConnection(
                f"redis_{connection_name}"
            )
        return self.redis_connections[connection_name]
    
    def get_webhook_client(self, webhook_name: str, webhook_url: str) -> CircuitBreakerWebhookClient:
        """Get or create webhook client with circuit breaker."""
        if webhook_name not in self.webhook_clients:
            self.webhook_clients[webhook_name] = CircuitBreakerWebhookClient(webhook_name, webhook_url)
        return self.webhook_clients[webhook_name]
    
    def get_all_stats(self) -> Dict[str, Dict[str, Any]]:
        """Get statistics for all connections."""
        stats = {
            "http_clients": {name: client.get_stats() for name, client in self.http_clients.items()},
            "database_connections": {name: conn.get_stats() for name, conn in self.database_connections.items()},
            "redis_connections": {name: conn.get_stats() for name, conn in self.redis_connections.items()},
            "webhook_clients": {name: client.get_stats() for name, client in self.webhook_clients.items()},
        }
        return stats
    
    async def shutdown(self):
        """Shutdown all connections."""
        # Close HTTP clients
        for client in self.http_clients.values():
            await client.close()
        
        # Close database connections
        for conn in self.database_connections.values():
            await conn.close()
        
        # Close Redis connections
        for conn in self.redis_connections.values():
            await conn.close()
        
        # Close webhook clients
        for client in self.webhook_clients.values():
            await client.close()
        
        # Shutdown circuit breaker manager
        await circuit_breaker_manager.shutdown()
        
        logger.info("External API manager shutdown complete")
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check on all connections."""
        health_status = {
            "status": "healthy",
            "timestamp": datetime.now(UTC).isoformat(),
            "connections": {},
        }
        
        # Check HTTP clients
        for name, client in self.http_clients.items():
            stats = client.get_stats()
            health_status["connections"][f"http_{name}"] = {
                "status": "healthy" if stats["state"] != "open" else "unhealthy",
                "state": stats["state"],
                "success_rate": stats["success_rate"],
            }
        
        # Check database connections
        for name, conn in self.database_connections.items():
            stats = conn.get_stats()
            health_status["connections"][f"database_{name}"] = {
                "status": "healthy" if stats["state"] != "open" else "unhealthy",
                "state": stats["state"],
                "success_rate": stats["success_rate"],
            }
        
        # Check Redis connections
        for name, conn in self.redis_connections.items():
            stats = conn.get_stats()
            health_status["connections"][f"redis_{name}"] = {
                "status": "healthy" if stats["state"] != "open" else "unhealthy",
                "state": stats["state"],
                "success_rate": stats["success_rate"],
            }
        
        # Determine overall status
        unhealthy_count = sum(
            1 for conn_status in health_status["connections"].values()
            if conn_status["status"] == "unhealthy"
        )
        
        if unhealthy_count > 0:
            if unhealthy_count == len(health_status["connections"]):
                health_status["status"] = "unhealthy"
            else:
                health_status["status"] = "degraded"
        
        return health_status


# Global external API manager
external_api_manager = ExternalAPIManager()

# Convenience functions
def get_http_client(service_name: str, base_url: Optional[str] = None) -> CircuitBreakerHTTPClient:
    """Get HTTP client with circuit breaker protection."""
    return external_api_manager.get_http_client(service_name, base_url)

def get_database() -> CircuitBreakerDatabaseConnection:
    """Get database connection with circuit breaker protection."""
    return external_api_manager.get_database_connection()

def get_redis() -> CircuitBreakerRedisConnection:
    """Get Redis connection with circuit breaker protection."""
    return external_api_manager.get_redis_connection()

def get_webhook_client(webhook_name: str, webhook_url: str) -> CircuitBreakerWebhookClient:
    """Get webhook client with circuit breaker protection."""
    return external_api_manager.get_webhook_client(webhook_name, webhook_url)


# Export
__all__ = [
    "APIResponse",
    "CircuitBreakerHTTPClient",
    "CircuitBreakerDatabaseConnection", 
    "CircuitBreakerRedisConnection",
    "CircuitBreakerWebhookClient",
    "ExternalAPIManager",
    "external_api_manager",
    "get_http_client",
    "get_database",
    "get_redis",
    "get_webhook_client",
]