"""Circuit Breaker Implementation for External API Resilience.

A comprehensive circuit breaker system to prevent cascade failures and ensure
system resilience when interacting with external APIs and services.

The circuit breaker implements the classic three-state pattern:
- CLOSED: Normal operation, requests pass through
- OPEN: Failure threshold exceeded, requests fail fast
- HALF_OPEN: Recovery period, limited requests allowed to test service health
"""

import asyncio
import time
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, Optional, Union
import logging
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
import random

from core.config import settings
from core.monitoring import logger, api_errors_total, log_alert


class CircuitBreakerState(Enum):
    """Circuit breaker states."""
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


@dataclass
class CircuitBreakerConfig:
    """Circuit breaker configuration."""
    failure_threshold: int = 5  # Number of failures to trigger OPEN state
    recovery_timeout: int = 60  # Seconds to wait before trying HALF_OPEN
    success_threshold: int = 2  # Successful requests in HALF_OPEN to go CLOSED
    timeout: float = 30.0  # Request timeout in seconds
    
    # Exponential backoff configuration
    exponential_backoff: bool = True
    max_backoff_time: int = 300  # Maximum backoff time in seconds
    backoff_multiplier: float = 2.0
    jitter: bool = True  # Add randomness to prevent thundering herd
    
    # Health check configuration
    health_check_enabled: bool = True
    health_check_interval: int = 30  # Seconds between health checks
    health_check_timeout: float = 5.0  # Health check timeout
    
    # Rate limiting for half-open state
    half_open_max_calls: int = 3  # Max concurrent calls in half-open state
    
    # Monitoring
    name: str = "default"
    service_type: str = "http"


@dataclass
class CircuitBreakerStats:
    """Circuit breaker statistics."""
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    consecutive_failures: int = 0
    consecutive_successes: int = 0
    last_failure_time: Optional[float] = None
    last_success_time: Optional[float] = None
    state_changes: int = 0
    last_state_change: Optional[float] = None
    
    # Performance metrics
    average_response_time: float = 0.0
    min_response_time: float = float('inf')
    max_response_time: float = 0.0
    
    # Health check stats
    health_check_failures: int = 0
    last_health_check: Optional[float] = None
    
    def success_rate(self) -> float:
        """Calculate success rate."""
        if self.total_requests == 0:
            return 1.0
        return self.successful_requests / self.total_requests
    
    def update_response_time(self, response_time: float):
        """Update response time statistics."""
        if self.average_response_time == 0:
            self.average_response_time = response_time
        else:
            # Exponential moving average
            self.average_response_time = 0.9 * self.average_response_time + 0.1 * response_time
        
        self.min_response_time = min(self.min_response_time, response_time)
        self.max_response_time = max(self.max_response_time, response_time)


class CircuitBreakerException(Exception):
    """Exception raised when circuit breaker is open."""
    pass


class CircuitBreakerOpenException(CircuitBreakerException):
    """Exception raised when circuit breaker is in OPEN state."""
    pass


class CircuitBreakerTimeoutException(CircuitBreakerException):
    """Exception raised when request times out."""
    pass


class CircuitBreaker:
    """Advanced circuit breaker implementation with comprehensive monitoring."""
    
    def __init__(self, config: CircuitBreakerConfig):
        self.config = config
        self.state = CircuitBreakerState.CLOSED
        self.stats = CircuitBreakerStats()
        self._lock = asyncio.Lock()
        self._half_open_calls = 0
        
        # Health check task
        self._health_check_task: Optional[asyncio.Task] = None
        self._health_check_func: Optional[Callable] = None
        
        logger.info(
            f"Circuit breaker initialized",
            extra={
                "name": self.config.name,
                "service_type": self.config.service_type,
                "failure_threshold": self.config.failure_threshold,
                "recovery_timeout": self.config.recovery_timeout,
            }
        )
    
    async def __call__(self, func: Callable, *args, **kwargs):
        """Make the circuit breaker callable."""
        return await self.call(func, *args, **kwargs)
    
    async def call(self, func: Callable, *args, **kwargs) -> Any:
        """Execute function through circuit breaker."""
        async with self._lock:
            await self._update_state()
            
            if self.state == CircuitBreakerState.OPEN:
                self._log_blocked_request()
                raise CircuitBreakerOpenException(
                    f"Circuit breaker {self.config.name} is OPEN. "
                    f"Last failure: {self._format_last_failure()}"
                )
            
            if self.state == CircuitBreakerState.HALF_OPEN:
                if self._half_open_calls >= self.config.half_open_max_calls:
                    raise CircuitBreakerOpenException(
                        f"Circuit breaker {self.config.name} is in HALF_OPEN state "
                        f"with maximum concurrent calls reached"
                    )
                self._half_open_calls += 1
        
        start_time = time.time()
        self.stats.total_requests += 1
        
        try:
            # Apply timeout
            result = await asyncio.wait_for(
                func(*args, **kwargs),
                timeout=self.config.timeout
            )
            
            response_time = time.time() - start_time
            await self._on_success(response_time)
            return result
            
        except asyncio.TimeoutError as e:
            response_time = time.time() - start_time
            await self._on_failure(CircuitBreakerTimeoutException(
                f"Request timeout after {self.config.timeout}s"
            ), response_time)
            raise CircuitBreakerTimeoutException(
                f"Request timeout after {self.config.timeout}s"
            ) from e
            
        except Exception as e:
            response_time = time.time() - start_time
            await self._on_failure(e, response_time)
            raise
        
        finally:
            if self.state == CircuitBreakerState.HALF_OPEN:
                async with self._lock:
                    self._half_open_calls -= 1
    
    async def _update_state(self):
        """Update circuit breaker state based on current conditions."""
        current_time = time.time()
        
        if self.state == CircuitBreakerState.OPEN:
            # Check if recovery timeout has passed
            if (self.stats.last_failure_time and 
                current_time - self.stats.last_failure_time >= self._get_backoff_time()):
                await self._transition_to_half_open()
        
        elif self.state == CircuitBreakerState.HALF_OPEN:
            # Check if we should transition back to CLOSED
            if self.stats.consecutive_successes >= self.config.success_threshold:
                await self._transition_to_closed()
    
    async def _on_success(self, response_time: float):
        """Handle successful request."""
        async with self._lock:
            self.stats.successful_requests += 1
            self.stats.consecutive_successes += 1
            self.stats.consecutive_failures = 0
            self.stats.last_success_time = time.time()
            self.stats.update_response_time(response_time)
            
            logger.debug(
                f"Circuit breaker success",
                extra={
                    "name": self.config.name,
                    "state": self.state.value,
                    "response_time": response_time,
                    "consecutive_successes": self.stats.consecutive_successes,
                }
            )
            
            # Transition to CLOSED if in HALF_OPEN and enough successes
            if (self.state == CircuitBreakerState.HALF_OPEN and
                self.stats.consecutive_successes >= self.config.success_threshold):
                await self._transition_to_closed()
    
    async def _on_failure(self, exception: Exception, response_time: float):
        """Handle failed request."""
        async with self._lock:
            self.stats.failed_requests += 1
            self.stats.consecutive_failures += 1
            self.stats.consecutive_successes = 0
            self.stats.last_failure_time = time.time()
            self.stats.update_response_time(response_time)
            
            logger.warning(
                f"Circuit breaker failure",
                extra={
                    "name": self.config.name,
                    "state": self.state.value,
                    "error": str(exception),
                    "response_time": response_time,
                    "consecutive_failures": self.stats.consecutive_failures,
                }
            )
            
            # Update error metrics
            api_errors_total.labels(
                endpoint=self.config.name,
                error_type=type(exception).__name__,
                status_code="circuit_breaker_failure",
            ).inc()
            
            # Transition to OPEN if failure threshold reached
            if (self.state == CircuitBreakerState.CLOSED and
                self.stats.consecutive_failures >= self.config.failure_threshold):
                await self._transition_to_open()
            elif self.state == CircuitBreakerState.HALF_OPEN:
                # Go back to OPEN on any failure in HALF_OPEN
                await self._transition_to_open()
    
    async def _transition_to_open(self):
        """Transition circuit breaker to OPEN state."""
        old_state = self.state
        self.state = CircuitBreakerState.OPEN
        self.stats.state_changes += 1
        self.stats.last_state_change = time.time()
        self._half_open_calls = 0
        
        logger.warning(
            f"Circuit breaker transitioned to OPEN",
            extra={
                "name": self.config.name,
                "old_state": old_state.value,
                "new_state": self.state.value,
                "consecutive_failures": self.stats.consecutive_failures,
                "failure_threshold": self.config.failure_threshold,
            }
        )
        
        # Send alert
        log_alert(
            alert_type="circuit_breaker_open",
            message=f"Circuit breaker {self.config.name} is now OPEN after {self.stats.consecutive_failures} consecutive failures",
            severity="warning",
            metadata={
                "circuit_breaker": self.config.name,
                "service_type": self.config.service_type,
                "consecutive_failures": self.stats.consecutive_failures,
                "success_rate": self.stats.success_rate(),
            }
        )
        
        # Start health checks if enabled
        if self.config.health_check_enabled and self._health_check_func:
            await self._start_health_checks()
    
    async def _transition_to_half_open(self):
        """Transition circuit breaker to HALF_OPEN state."""
        old_state = self.state
        self.state = CircuitBreakerState.HALF_OPEN
        self.stats.state_changes += 1
        self.stats.last_state_change = time.time()
        self.stats.consecutive_successes = 0
        self._half_open_calls = 0
        
        logger.info(
            f"Circuit breaker transitioned to HALF_OPEN",
            extra={
                "name": self.config.name,
                "old_state": old_state.value,
                "new_state": self.state.value,
            }
        )
        
        # Stop health checks
        await self._stop_health_checks()
    
    async def _transition_to_closed(self):
        """Transition circuit breaker to CLOSED state."""
        old_state = self.state
        self.state = CircuitBreakerState.CLOSED
        self.stats.state_changes += 1
        self.stats.last_state_change = time.time()
        self.stats.consecutive_failures = 0
        self._half_open_calls = 0
        
        logger.info(
            f"Circuit breaker transitioned to CLOSED",
            extra={
                "name": self.config.name,
                "old_state": old_state.value,
                "new_state": self.state.value,
                "consecutive_successes": self.stats.consecutive_successes,
            }
        )
        
        # Send recovery alert
        log_alert(
            alert_type="circuit_breaker_recovered",
            message=f"Circuit breaker {self.config.name} has recovered and is now CLOSED",
            severity="info",
            metadata={
                "circuit_breaker": self.config.name,
                "service_type": self.config.service_type,
                "consecutive_successes": self.stats.consecutive_successes,
            }
        )
    
    def _get_backoff_time(self) -> float:
        """Calculate exponential backoff time."""
        if not self.config.exponential_backoff:
            return self.config.recovery_timeout
        
        # Calculate exponential backoff
        backoff = self.config.recovery_timeout * (
            self.config.backoff_multiplier ** min(self.stats.consecutive_failures, 10)
        )
        
        # Cap at maximum
        backoff = min(backoff, self.config.max_backoff_time)
        
        # Add jitter to prevent thundering herd
        if self.config.jitter:
            jitter_range = backoff * 0.1
            backoff += random.uniform(-jitter_range, jitter_range)
        
        return max(backoff, self.config.recovery_timeout)
    
    def _format_last_failure(self) -> str:
        """Format last failure time for error messages."""
        if not self.stats.last_failure_time:
            return "never"
        
        delta = time.time() - self.stats.last_failure_time
        if delta < 60:
            return f"{delta:.1f} seconds ago"
        elif delta < 3600:
            return f"{delta/60:.1f} minutes ago"
        else:
            return f"{delta/3600:.1f} hours ago"
    
    def _log_blocked_request(self):
        """Log blocked request due to open circuit."""
        logger.warning(
            f"Request blocked by circuit breaker",
            extra={
                "name": self.config.name,
                "state": self.state.value,
                "consecutive_failures": self.stats.consecutive_failures,
                "last_failure": self._format_last_failure(),
                "next_retry_in": self._get_backoff_time() - (
                    time.time() - (self.stats.last_failure_time or 0)
                ),
            }
        )
    
    def set_health_check(self, health_check_func: Callable):
        """Set health check function for the circuit breaker."""
        self._health_check_func = health_check_func
    
    async def _start_health_checks(self):
        """Start periodic health checks."""
        if self._health_check_task and not self._health_check_task.done():
            return
        
        self._health_check_task = asyncio.create_task(self._health_check_loop())
    
    async def _stop_health_checks(self):
        """Stop periodic health checks."""
        if self._health_check_task and not self._health_check_task.done():
            self._health_check_task.cancel()
            try:
                await self._health_check_task
            except asyncio.CancelledError:
                pass
    
    async def _health_check_loop(self):
        """Periodic health check loop."""
        while self.state == CircuitBreakerState.OPEN:
            try:
                await asyncio.sleep(self.config.health_check_interval)
                
                if self._health_check_func and self.state == CircuitBreakerState.OPEN:
                    try:
                        # Run health check with timeout
                        await asyncio.wait_for(
                            self._health_check_func(),
                            timeout=self.config.health_check_timeout
                        )
                        
                        # Health check passed, transition to HALF_OPEN
                        async with self._lock:
                            await self._transition_to_half_open()
                        break
                        
                    except Exception as e:
                        self.stats.health_check_failures += 1
                        self.stats.last_health_check = time.time()
                        
                        logger.debug(
                            f"Health check failed for circuit breaker",
                            extra={
                                "name": self.config.name,
                                "error": str(e),
                                "health_check_failures": self.stats.health_check_failures,
                            }
                        )
                        
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(
                    f"Error in health check loop for circuit breaker {self.config.name}",
                    extra={"error": str(e)}
                )
    
    def get_stats(self) -> Dict[str, Any]:
        """Get circuit breaker statistics."""
        return {
            "name": self.config.name,
            "service_type": self.config.service_type,
            "state": self.state.value,
            "total_requests": self.stats.total_requests,
            "successful_requests": self.stats.successful_requests,
            "failed_requests": self.stats.failed_requests,
            "success_rate": self.stats.success_rate(),
            "consecutive_failures": self.stats.consecutive_failures,
            "consecutive_successes": self.stats.consecutive_successes,
            "state_changes": self.stats.state_changes,
            "last_state_change": self.stats.last_state_change,
            "last_failure_time": self.stats.last_failure_time,
            "last_success_time": self.stats.last_success_time,
            "average_response_time": self.stats.average_response_time,
            "min_response_time": self.stats.min_response_time if self.stats.min_response_time != float('inf') else 0,
            "max_response_time": self.stats.max_response_time,
            "health_check_failures": self.stats.health_check_failures,
            "last_health_check": self.stats.last_health_check,
            "half_open_calls": self._half_open_calls,
            "config": {
                "failure_threshold": self.config.failure_threshold,
                "recovery_timeout": self.config.recovery_timeout,
                "success_threshold": self.config.success_threshold,
                "timeout": self.config.timeout,
                "exponential_backoff": self.config.exponential_backoff,
                "max_backoff_time": self.config.max_backoff_time,
            }
        }
    
    async def reset(self):
        """Reset circuit breaker to CLOSED state."""
        async with self._lock:
            old_state = self.state
            self.state = CircuitBreakerState.CLOSED
            self.stats = CircuitBreakerStats()
            self._half_open_calls = 0
            
            await self._stop_health_checks()
            
            logger.info(
                f"Circuit breaker manually reset",
                extra={
                    "name": self.config.name,
                    "old_state": old_state.value,
                    "new_state": self.state.value,
                }
            )
    
    async def force_open(self):
        """Forcefully open the circuit breaker."""
        async with self._lock:
            old_state = self.state
            await self._transition_to_open()
            
            logger.warning(
                f"Circuit breaker manually forced open",
                extra={
                    "name": self.config.name,
                    "old_state": old_state.value,
                }
            )


class CircuitBreakerManager:
    """Manager for multiple circuit breakers."""
    
    def __init__(self):
        self._circuit_breakers: Dict[str, CircuitBreaker] = {}
    
    def get_circuit_breaker(self, name: str, config: Optional[CircuitBreakerConfig] = None) -> CircuitBreaker:
        """Get or create a circuit breaker."""
        if name not in self._circuit_breakers:
            if not config:
                config = CircuitBreakerConfig(name=name)
            self._circuit_breakers[name] = CircuitBreaker(config)
        
        return self._circuit_breakers[name]
    
    def get_all_stats(self) -> Dict[str, Dict[str, Any]]:
        """Get statistics for all circuit breakers."""
        return {
            name: cb.get_stats()
            for name, cb in self._circuit_breakers.items()
        }
    
    async def reset_all(self):
        """Reset all circuit breakers."""
        for cb in self._circuit_breakers.values():
            await cb.reset()
        
        logger.info("All circuit breakers reset")
    
    async def shutdown(self):
        """Shutdown all circuit breakers."""
        tasks = []
        for cb in self._circuit_breakers.values():
            if cb._health_check_task and not cb._health_check_task.done():
                tasks.append(cb._stop_health_checks())
        
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        
        logger.info("Circuit breaker manager shutdown complete")


# Global circuit breaker manager
circuit_breaker_manager = CircuitBreakerManager()


def circuit_breaker(
    name: str,
    failure_threshold: int = 5,
    recovery_timeout: int = 60,
    success_threshold: int = 2,
    timeout: float = 30.0,
    service_type: str = "http",
    **kwargs
):
    """Decorator to apply circuit breaker pattern to functions."""
    
    config = CircuitBreakerConfig(
        name=name,
        failure_threshold=failure_threshold,
        recovery_timeout=recovery_timeout,
        success_threshold=success_threshold,
        timeout=timeout,
        service_type=service_type,
        **kwargs
    )
    
    cb = circuit_breaker_manager.get_circuit_breaker(name, config)
    
    def decorator(func: Callable):
        if asyncio.iscoroutinefunction(func):
            async def async_wrapper(*args, **kwargs):
                return await cb.call(func, *args, **kwargs)
            return async_wrapper
        else:
            def sync_wrapper(*args, **kwargs):
                # For sync functions, run in thread pool
                async def async_func():
                    import concurrent.futures
                    loop = asyncio.get_event_loop()
                    with concurrent.futures.ThreadPoolExecutor() as pool:
                        return await loop.run_in_executor(pool, func, *args, **kwargs)
                
                return asyncio.run(cb.call(async_func))
            return sync_wrapper
    
    return decorator


@asynccontextmanager
async def circuit_breaker_context(
    name: str,
    config: Optional[CircuitBreakerConfig] = None
):
    """Context manager for circuit breaker operations."""
    if not config:
        config = CircuitBreakerConfig(name=name)
    
    cb = circuit_breaker_manager.get_circuit_breaker(name, config)
    
    try:
        yield cb
    finally:
        # Context cleanup if needed
        pass


# Export
__all__ = [
    "CircuitBreaker",
    "CircuitBreakerConfig", 
    "CircuitBreakerState",
    "CircuitBreakerStats",
    "CircuitBreakerException",
    "CircuitBreakerOpenException",
    "CircuitBreakerTimeoutException",
    "CircuitBreakerManager",
    "circuit_breaker_manager",
    "circuit_breaker",
    "circuit_breaker_context",
]