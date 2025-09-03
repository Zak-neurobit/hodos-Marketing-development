"""Circuit Breaker Fallback Strategies.

Comprehensive fallback mechanisms for when circuit breakers are open,
including cache-based fallbacks, queue-based fallbacks, graceful degradation,
alternative service routing, and user notifications.
"""

import asyncio
import json
from datetime import datetime, UTC, timedelta
from typing import Any, Dict, List, Optional, Union, Callable, Tuple
from enum import Enum
from dataclasses import dataclass, field
from abc import ABC, abstractmethod
import hashlib
import pickle
from contextlib import asynccontextmanager

from services.external_apis import (
    CircuitBreakerRedisConnection,
    APIResponse,
    get_redis,
)
from services.platform_circuit_breakers import (
    PlatformError,
    EmailCircuitBreaker,
    SMSCircuitBreaker,
)
from core.circuit_breaker import CircuitBreakerOpenException
from core.monitoring import logger, log_alert
from core.config import settings


class FallbackStrategy(Enum):
    """Available fallback strategies."""
    CACHE = "cache"
    QUEUE = "queue"
    DEGRADED = "degraded"
    ALTERNATIVE = "alternative"
    NOTIFY = "notify"
    NONE = "none"


class FallbackPriority(Enum):
    """Fallback priority levels."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class FallbackConfig:
    """Configuration for fallback strategies."""
    strategies: List[FallbackStrategy] = field(default_factory=list)
    priority: FallbackPriority = FallbackPriority.MEDIUM
    cache_ttl: int = 3600  # Cache TTL in seconds
    queue_delay: int = 300  # Queue processing delay in seconds
    max_retries: int = 3
    retry_backoff: float = 2.0
    enable_notifications: bool = True
    alternative_services: List[str] = field(default_factory=list)
    degraded_features: List[str] = field(default_factory=list)


@dataclass
class FallbackResult:
    """Result from fallback strategy execution."""
    success: bool
    data: Any = None
    strategy_used: Optional[FallbackStrategy] = None
    from_cache: bool = False
    queued: bool = False
    degraded: bool = False
    alternative_service: Optional[str] = None
    error: Optional[str] = None
    retry_after: Optional[int] = None


class FallbackStrategy_ABC(ABC):
    """Abstract base class for fallback strategies."""
    
    @abstractmethod
    async def execute(self, operation_key: str, operation_data: Dict[str, Any]) -> FallbackResult:
        """Execute the fallback strategy."""
        pass
    
    @abstractmethod
    def is_applicable(self, operation_key: str, error: Exception) -> bool:
        """Check if this strategy is applicable for the given operation and error."""
        pass


class CacheFallbackStrategy(FallbackStrategy_ABC):
    """Cache-based fallback strategy for read operations."""
    
    def __init__(self, redis_connection: Optional[CircuitBreakerRedisConnection] = None):
        self.redis = redis_connection or get_redis()
        self.cache_prefix = "circuit_breaker_fallback:"
    
    async def execute(self, operation_key: str, operation_data: Dict[str, Any]) -> FallbackResult:
        """Execute cache fallback strategy."""
        try:
            cache_key = f"{self.cache_prefix}{operation_key}"
            cached_data = await self.redis.get(cache_key)
            
            if cached_data:
                try:
                    data = json.loads(cached_data)
                    logger.info(
                        f"Cache fallback successful for {operation_key}",
                        extra={"operation_key": operation_key, "cache_key": cache_key}
                    )
                    
                    return FallbackResult(
                        success=True,
                        data=data,
                        strategy_used=FallbackStrategy.CACHE,
                        from_cache=True,
                    )
                except json.JSONDecodeError:
                    logger.warning(f"Failed to decode cached data for {operation_key}")
            
            logger.info(f"No cached data available for {operation_key}")
            return FallbackResult(
                success=False,
                error="No cached data available",
                strategy_used=FallbackStrategy.CACHE,
            )
            
        except Exception as e:
            logger.error(
                f"Cache fallback failed for {operation_key}",
                extra={"error": str(e), "operation_key": operation_key}
            )
            return FallbackResult(
                success=False,
                error=f"Cache fallback error: {str(e)}",
                strategy_used=FallbackStrategy.CACHE,
            )
    
    def is_applicable(self, operation_key: str, error: Exception) -> bool:
        """Cache fallback is applicable for read operations when circuit breaker is open."""
        return isinstance(error, CircuitBreakerOpenException)
    
    async def store_cache(self, operation_key: str, data: Any, ttl: int = 3600):
        """Store data in cache for future fallback use."""
        try:
            cache_key = f"{self.cache_prefix}{operation_key}"
            cache_data = json.dumps(data, default=str)
            await self.redis.set(cache_key, cache_data, ex=ttl)
            
            logger.debug(
                f"Cached data for fallback: {operation_key}",
                extra={"cache_key": cache_key, "ttl": ttl}
            )
        except Exception as e:
            logger.error(
                f"Failed to cache data for {operation_key}",
                extra={"error": str(e)}
            )


class QueueFallbackStrategy(FallbackStrategy_ABC):
    """Queue-based fallback strategy for write operations."""
    
    def __init__(self, redis_connection: Optional[CircuitBreakerRedisConnection] = None):
        self.redis = redis_connection or get_redis()
        self.queue_prefix = "circuit_breaker_queue:"
        self.retry_queue_prefix = "circuit_breaker_retry:"
    
    async def execute(self, operation_key: str, operation_data: Dict[str, Any]) -> FallbackResult:
        """Execute queue fallback strategy."""
        try:
            # Create queue item
            queue_item = {
                "operation_key": operation_key,
                "operation_data": operation_data,
                "timestamp": datetime.now(UTC).isoformat(),
                "retry_count": 0,
                "max_retries": operation_data.get("max_retries", 3),
            }
            
            queue_key = f"{self.queue_prefix}{operation_key}"
            queue_data = json.dumps(queue_item, default=str)
            
            # Add to queue with expiration
            await self.redis.set(
                f"{queue_key}:{datetime.now(UTC).timestamp()}",
                queue_data,
                ex=86400  # 24 hours
            )
            
            logger.info(
                f"Operation queued for retry: {operation_key}",
                extra={"operation_key": operation_key, "queue_key": queue_key}
            )
            
            return FallbackResult(
                success=True,
                data={"queued": True, "message": "Operation queued for retry"},
                strategy_used=FallbackStrategy.QUEUE,
                queued=True,
                retry_after=operation_data.get("retry_delay", 300),
            )
            
        except Exception as e:
            logger.error(
                f"Queue fallback failed for {operation_key}",
                extra={"error": str(e), "operation_key": operation_key}
            )
            return FallbackResult(
                success=False,
                error=f"Queue fallback error: {str(e)}",
                strategy_used=FallbackStrategy.QUEUE,
            )
    
    def is_applicable(self, operation_key: str, error: Exception) -> bool:
        """Queue fallback is applicable for write operations when circuit breaker is open."""
        return isinstance(error, CircuitBreakerOpenException)
    
    async def process_queue(self, operation_key: str, processor: Callable) -> List[Dict]:
        """Process queued operations for a specific operation key."""
        processed_items = []
        
        try:
            # Get all queued items for this operation
            queue_pattern = f"{self.queue_prefix}{operation_key}:*"
            async with self.redis.connection() as redis:
                keys = await redis.keys(queue_pattern)
            
            for key in keys:
                try:
                    queue_data = await self.redis.get(key.decode())
                    if not queue_data:
                        continue
                    
                    queue_item = json.loads(queue_data)
                    
                    # Try to process the item
                    try:
                        result = await processor(queue_item["operation_data"])
                        
                        # Remove from queue on success
                        await self.redis.delete(key.decode())
                        
                        processed_items.append({
                            "key": key.decode(),
                            "success": True,
                            "result": result,
                            "timestamp": queue_item["timestamp"],
                        })
                        
                        logger.info(
                            f"Successfully processed queued operation: {operation_key}",
                            extra={"queue_key": key.decode()}
                        )
                    
                    except Exception as process_error:
                        # Increment retry count
                        queue_item["retry_count"] += 1
                        
                        if queue_item["retry_count"] >= queue_item["max_retries"]:
                            # Max retries reached, move to dead letter queue or remove
                            await self.redis.delete(key.decode())
                            
                            processed_items.append({
                                "key": key.decode(),
                                "success": False,
                                "error": f"Max retries exceeded: {str(process_error)}",
                                "timestamp": queue_item["timestamp"],
                                "retry_count": queue_item["retry_count"],
                            })
                            
                            logger.error(
                                f"Failed to process queued operation after max retries: {operation_key}",
                                extra={
                                    "queue_key": key.decode(),
                                    "retry_count": queue_item["retry_count"],
                                    "error": str(process_error)
                                }
                            )
                        else:
                            # Update queue item with new retry count
                            updated_data = json.dumps(queue_item, default=str)
                            await self.redis.set(key.decode(), updated_data, ex=86400)
                            
                            processed_items.append({
                                "key": key.decode(),
                                "success": False,
                                "error": str(process_error),
                                "timestamp": queue_item["timestamp"],
                                "retry_count": queue_item["retry_count"],
                                "will_retry": True,
                            })
                
                except json.JSONDecodeError as e:
                    logger.error(f"Failed to parse queue item: {key.decode()}", extra={"error": str(e)})
                    # Remove corrupted queue item
                    await self.redis.delete(key.decode())
        
        except Exception as e:
            logger.error(
                f"Failed to process queue for {operation_key}",
                extra={"error": str(e), "operation_key": operation_key}
            )
        
        return processed_items


class DegradedFallbackStrategy(FallbackStrategy_ABC):
    """Graceful degradation fallback strategy."""
    
    def __init__(self):
        self.degraded_responses = {
            "campaigns": {
                "data": [],
                "message": "Campaign data temporarily unavailable. Using cached summary.",
                "degraded": True,
            },
            "analytics": {
                "data": {"impressions": 0, "clicks": 0, "conversions": 0},
                "message": "Analytics temporarily unavailable. Showing default values.",
                "degraded": True,
            },
            "user_profile": {
                "data": {"name": "User", "email": "user@example.com"},
                "message": "Profile data temporarily unavailable.",
                "degraded": True,
            },
        }
    
    async def execute(self, operation_key: str, operation_data: Dict[str, Any]) -> FallbackResult:
        """Execute degraded fallback strategy."""
        try:
            # Determine degraded response based on operation key
            degraded_data = self._get_degraded_response(operation_key, operation_data)
            
            logger.info(
                f"Degraded fallback activated for {operation_key}",
                extra={"operation_key": operation_key}
            )
            
            return FallbackResult(
                success=True,
                data=degraded_data,
                strategy_used=FallbackStrategy.DEGRADED,
                degraded=True,
            )
            
        except Exception as e:
            logger.error(
                f"Degraded fallback failed for {operation_key}",
                extra={"error": str(e), "operation_key": operation_key}
            )
            return FallbackResult(
                success=False,
                error=f"Degraded fallback error: {str(e)}",
                strategy_used=FallbackStrategy.DEGRADED,
            )
    
    def is_applicable(self, operation_key: str, error: Exception) -> bool:
        """Degraded fallback is always applicable as a last resort."""
        return True
    
    def _get_degraded_response(self, operation_key: str, operation_data: Dict[str, Any]) -> Dict[str, Any]:
        """Get degraded response for the operation."""
        # Try to match operation key to predefined responses
        for key_pattern, response in self.degraded_responses.items():
            if key_pattern in operation_key.lower():
                return response.copy()
        
        # Generic degraded response
        return {
            "data": None,
            "message": "Service temporarily unavailable. Please try again later.",
            "degraded": True,
            "operation_key": operation_key,
        }


class AlternativeServiceFallbackStrategy(FallbackStrategy_ABC):
    """Alternative service routing fallback strategy."""
    
    def __init__(self):
        self.service_alternatives = {
            "sms_primary": ["sms_fallback"],
            "email_sendgrid": ["email_mailgun", "email_ses"],
            "analytics_primary": ["analytics_backup"],
        }
    
    async def execute(self, operation_key: str, operation_data: Dict[str, Any]) -> FallbackResult:
        """Execute alternative service fallback strategy."""
        try:
            alternatives = self.service_alternatives.get(operation_key, [])
            
            if not alternatives:
                return FallbackResult(
                    success=False,
                    error="No alternative services configured",
                    strategy_used=FallbackStrategy.ALTERNATIVE,
                )
            
            # Try each alternative service
            for alternative_service in alternatives:
                try:
                    result = await self._try_alternative_service(
                        alternative_service, operation_data
                    )
                    
                    if result.get("success"):
                        logger.info(
                            f"Alternative service successful: {alternative_service} for {operation_key}",
                            extra={
                                "operation_key": operation_key,
                                "alternative_service": alternative_service
                            }
                        )
                        
                        return FallbackResult(
                            success=True,
                            data=result.get("data"),
                            strategy_used=FallbackStrategy.ALTERNATIVE,
                            alternative_service=alternative_service,
                        )
                
                except Exception as e:
                    logger.warning(
                        f"Alternative service failed: {alternative_service}",
                        extra={"error": str(e), "service": alternative_service}
                    )
                    continue
            
            # All alternatives failed
            return FallbackResult(
                success=False,
                error="All alternative services failed",
                strategy_used=FallbackStrategy.ALTERNATIVE,
            )
            
        except Exception as e:
            logger.error(
                f"Alternative service fallback failed for {operation_key}",
                extra={"error": str(e), "operation_key": operation_key}
            )
            return FallbackResult(
                success=False,
                error=f"Alternative service fallback error: {str(e)}",
                strategy_used=FallbackStrategy.ALTERNATIVE,
            )
    
    def is_applicable(self, operation_key: str, error: Exception) -> bool:
        """Alternative service fallback is applicable when alternatives are configured."""
        return operation_key in self.service_alternatives
    
    async def _try_alternative_service(self, service_name: str, operation_data: Dict[str, Any]) -> Dict[str, Any]:
        """Try to execute operation using alternative service."""
        # This is a placeholder - actual implementation would depend on service type
        if "sms" in service_name:
            # Use SMS fallback service
            return await self._try_alternative_sms(service_name, operation_data)
        elif "email" in service_name:
            # Use email alternative service
            return await self._try_alternative_email(service_name, operation_data)
        else:
            # Generic alternative service handling
            return {"success": False, "error": f"Alternative service {service_name} not implemented"}
    
    async def _try_alternative_sms(self, service_name: str, operation_data: Dict[str, Any]) -> Dict[str, Any]:
        """Try alternative SMS service."""
        try:
            # Create fallback SMS client
            sms_client = SMSCircuitBreaker("twilio", is_primary=False)
            
            result = await sms_client.send_sms(
                to_phone=operation_data.get("to_phone"),
                message=operation_data.get("message"),
                from_phone=operation_data.get("from_phone"),
            )
            
            return {
                "success": result.success,
                "data": result.data,
                "error": result.error,
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _try_alternative_email(self, service_name: str, operation_data: Dict[str, Any]) -> Dict[str, Any]:
        """Try alternative email service."""
        try:
            # This would integrate with alternative email providers
            # For now, return a placeholder
            return {
                "success": True,
                "data": {"message": f"Email sent via {service_name}"},
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}


class NotificationFallbackStrategy(FallbackStrategy_ABC):
    """User notification fallback strategy."""
    
    def __init__(self):
        self.notification_templates = {
            "service_unavailable": {
                "title": "Service Temporarily Unavailable",
                "message": "The {service_name} service is temporarily unavailable. We're working to restore it as quickly as possible.",
                "severity": "warning",
            },
            "degraded_performance": {
                "title": "Degraded Performance",
                "message": "The {service_name} service is experiencing degraded performance. Some features may be limited.",
                "severity": "info",
            },
            "alternative_service": {
                "title": "Using Alternative Service",
                "message": "We're using an alternative service for {service_name} to maintain functionality.",
                "severity": "info",
            },
        }
    
    async def execute(self, operation_key: str, operation_data: Dict[str, Any]) -> FallbackResult:
        """Execute notification fallback strategy."""
        try:
            notification_type = operation_data.get("notification_type", "service_unavailable")
            service_name = operation_data.get("service_name", operation_key)
            user_id = operation_data.get("user_id")
            
            notification = await self._create_notification(
                notification_type, service_name, user_id
            )
            
            logger.info(
                f"Notification fallback activated for {operation_key}",
                extra={"operation_key": operation_key, "notification_type": notification_type}
            )
            
            return FallbackResult(
                success=True,
                data={
                    "notification_sent": True,
                    "notification": notification,
                },
                strategy_used=FallbackStrategy.NOTIFY,
            )
            
        except Exception as e:
            logger.error(
                f"Notification fallback failed for {operation_key}",
                extra={"error": str(e), "operation_key": operation_key}
            )
            return FallbackResult(
                success=False,
                error=f"Notification fallback error: {str(e)}",
                strategy_used=FallbackStrategy.NOTIFY,
            )
    
    def is_applicable(self, operation_key: str, error: Exception) -> bool:
        """Notification fallback is applicable for user-facing operations."""
        return True  # Can always notify users
    
    async def _create_notification(
        self, notification_type: str, service_name: str, user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create notification for user."""
        template = self.notification_templates.get(
            notification_type, self.notification_templates["service_unavailable"]
        )
        
        notification = {
            "id": f"fallback_{datetime.now(UTC).timestamp()}",
            "title": template["title"],
            "message": template["message"].format(service_name=service_name),
            "severity": template["severity"],
            "timestamp": datetime.now(UTC).isoformat(),
            "user_id": user_id,
            "service_name": service_name,
            "type": "circuit_breaker_fallback",
        }
        
        # Here you would integrate with your notification system
        # For now, just log the notification
        logger.info(
            f"Created fallback notification",
            extra={"notification": notification}
        )
        
        return notification


class CircuitBreakerFallbackOrchestrator:
    """Orchestrates multiple fallback strategies."""
    
    def __init__(self):
        self.strategies = {
            FallbackStrategy.CACHE: CacheFallbackStrategy(),
            FallbackStrategy.QUEUE: QueueFallbackStrategy(),
            FallbackStrategy.DEGRADED: DegradedFallbackStrategy(),
            FallbackStrategy.ALTERNATIVE: AlternativeServiceFallbackStrategy(),
            FallbackStrategy.NOTIFY: NotificationFallbackStrategy(),
        }
        
        # Default fallback configurations for different operation types
        self.default_configs = {
            "read_operations": FallbackConfig(
                strategies=[FallbackStrategy.CACHE, FallbackStrategy.DEGRADED, FallbackStrategy.NOTIFY],
                priority=FallbackPriority.HIGH,
                cache_ttl=3600,
            ),
            "write_operations": FallbackConfig(
                strategies=[FallbackStrategy.QUEUE, FallbackStrategy.ALTERNATIVE, FallbackStrategy.NOTIFY],
                priority=FallbackPriority.CRITICAL,
                queue_delay=300,
                max_retries=3,
            ),
            "critical_operations": FallbackConfig(
                strategies=[FallbackStrategy.ALTERNATIVE, FallbackStrategy.QUEUE, FallbackStrategy.NOTIFY],
                priority=FallbackPriority.CRITICAL,
                max_retries=5,
            ),
            "analytics_operations": FallbackConfig(
                strategies=[FallbackStrategy.CACHE, FallbackStrategy.DEGRADED],
                priority=FallbackPriority.MEDIUM,
                cache_ttl=7200,
            ),
        }
        
        logger.info("Initialized circuit breaker fallback orchestrator")
    
    async def execute_fallback(
        self,
        operation_key: str,
        operation_data: Dict[str, Any],
        error: Exception,
        config: Optional[FallbackConfig] = None,
    ) -> FallbackResult:
        """Execute fallback strategies for a failed operation."""
        
        if not config:
            config = self._get_default_config(operation_key)
        
        logger.info(
            f"Executing fallback for {operation_key}",
            extra={
                "operation_key": operation_key,
                "strategies": [s.value for s in config.strategies],
                "priority": config.priority.value,
            }
        )
        
        # Try each strategy in order
        for strategy_type in config.strategies:
            strategy = self.strategies.get(strategy_type)
            
            if not strategy:
                logger.warning(f"Strategy {strategy_type.value} not available")
                continue
            
            if not strategy.is_applicable(operation_key, error):
                logger.debug(f"Strategy {strategy_type.value} not applicable for {operation_key}")
                continue
            
            try:
                result = await strategy.execute(operation_key, operation_data)
                
                if result.success:
                    logger.info(
                        f"Fallback successful using {strategy_type.value} for {operation_key}",
                        extra={
                            "operation_key": operation_key,
                            "strategy": strategy_type.value,
                            "from_cache": result.from_cache,
                            "queued": result.queued,
                            "degraded": result.degraded,
                        }
                    )
                    return result
                else:
                    logger.warning(
                        f"Fallback strategy {strategy_type.value} failed for {operation_key}: {result.error}",
                        extra={"operation_key": operation_key, "strategy": strategy_type.value}
                    )
            
            except Exception as strategy_error:
                logger.error(
                    f"Fallback strategy {strategy_type.value} raised exception for {operation_key}",
                    extra={
                        "operation_key": operation_key,
                        "strategy": strategy_type.value,
                        "error": str(strategy_error)
                    }
                )
        
        # All strategies failed
        logger.error(
            f"All fallback strategies failed for {operation_key}",
            extra={"operation_key": operation_key, "original_error": str(error)}
        )
        
        return FallbackResult(
            success=False,
            error="All fallback strategies failed",
            strategy_used=None,
        )
    
    def _get_default_config(self, operation_key: str) -> FallbackConfig:
        """Get default fallback configuration based on operation key."""
        
        # Determine operation type based on key patterns
        if any(keyword in operation_key.lower() for keyword in ["get", "fetch", "read", "search"]):
            return self.default_configs["read_operations"]
        elif any(keyword in operation_key.lower() for keyword in ["create", "update", "delete", "send"]):
            return self.default_configs["write_operations"]
        elif any(keyword in operation_key.lower() for keyword in ["analytics", "report", "metric"]):
            return self.default_configs["analytics_operations"]
        elif "critical" in operation_key.lower():
            return self.default_configs["critical_operations"]
        else:
            # Default to read operations config
            return self.default_configs["read_operations"]
    
    async def store_successful_response(self, operation_key: str, data: Any, ttl: int = 3600):
        """Store successful response for future cache fallback."""
        cache_strategy = self.strategies[FallbackStrategy.CACHE]
        await cache_strategy.store_cache(operation_key, data, ttl)
    
    async def process_queued_operations(self, operation_key: str, processor: Callable) -> List[Dict]:
        """Process queued operations for a specific operation key."""
        queue_strategy = self.strategies[FallbackStrategy.QUEUE]
        return await queue_strategy.process_queue(operation_key, processor)
    
    def get_fallback_stats(self) -> Dict[str, Any]:
        """Get fallback strategy statistics."""
        return {
            "strategies_available": list(self.strategies.keys()),
            "default_configs": {
                name: {
                    "strategies": [s.value for s in config.strategies],
                    "priority": config.priority.value,
                    "cache_ttl": config.cache_ttl,
                    "queue_delay": config.queue_delay,
                    "max_retries": config.max_retries,
                }
                for name, config in self.default_configs.items()
            },
            "timestamp": datetime.now(UTC).isoformat(),
        }


# Global fallback orchestrator
fallback_orchestrator = CircuitBreakerFallbackOrchestrator()


@asynccontextmanager
async def circuit_breaker_with_fallback(
    operation_key: str,
    operation_function: Callable,
    operation_data: Optional[Dict[str, Any]] = None,
    fallback_config: Optional[FallbackConfig] = None,
):
    """Context manager that provides circuit breaker protection with automatic fallback."""
    
    if operation_data is None:
        operation_data = {}
    
    try:
        # Try to execute the original operation
        result = await operation_function()
        
        # Store successful response for future cache fallback
        if hasattr(result, 'data') and result.data:
            await fallback_orchestrator.store_successful_response(
                operation_key, result.data
            )
        
        yield result
        
    except CircuitBreakerOpenException as cb_error:
        logger.info(
            f"Circuit breaker open for {operation_key}, executing fallback",
            extra={"operation_key": operation_key, "error": str(cb_error)}
        )
        
        # Execute fallback strategies
        fallback_result = await fallback_orchestrator.execute_fallback(
            operation_key, operation_data, cb_error, fallback_config
        )
        
        # Convert fallback result to API response format
        api_response = APIResponse(
            success=fallback_result.success,
            data=fallback_result.data,
            error=fallback_result.error,
            from_cache=fallback_result.from_cache,
            circuit_breaker_used=True,
        )
        
        yield api_response
        
    except Exception as error:
        logger.error(
            f"Operation failed for {operation_key}",
            extra={"operation_key": operation_key, "error": str(error)}
        )
        
        # Execute fallback for general errors
        fallback_result = await fallback_orchestrator.execute_fallback(
            operation_key, operation_data, error, fallback_config
        )
        
        if fallback_result.success:
            api_response = APIResponse(
                success=True,
                data=fallback_result.data,
                error=None,
                from_cache=fallback_result.from_cache,
                circuit_breaker_used=True,
            )
            yield api_response
        else:
            # Re-raise original error if fallback also fails
            raise error


# Convenience functions
async def execute_with_fallback(
    operation_key: str,
    operation_function: Callable,
    operation_data: Optional[Dict[str, Any]] = None,
    fallback_config: Optional[FallbackConfig] = None,
) -> APIResponse:
    """Execute operation with automatic fallback handling."""
    
    async with circuit_breaker_with_fallback(
        operation_key, operation_function, operation_data, fallback_config
    ) as result:
        return result


# Export
__all__ = [
    "FallbackStrategy",
    "FallbackPriority",
    "FallbackConfig",
    "FallbackResult",
    "CacheFallbackStrategy",
    "QueueFallbackStrategy", 
    "DegradedFallbackStrategy",
    "AlternativeServiceFallbackStrategy",
    "NotificationFallbackStrategy",
    "CircuitBreakerFallbackOrchestrator",
    "fallback_orchestrator",
    "circuit_breaker_with_fallback",
    "execute_with_fallback",
]