"""Retry Handler - Exponential backoff and retry logic for API calls.

This module provides comprehensive retry handling with exponential backoff,
jitter, and configurable retry strategies for all marketing platform APIs.
"""

import asyncio
import random
import time
from typing import Any, Callable, Optional

# Optional dependencies with fallbacks
try:
    from loguru import logger
except ImportError:
    import logging

    logger = logging.getLogger(__name__)


class RetryConfig:
    """Configuration for retry behavior."""

    def __init__(
        self,
        max_attempts: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 60.0,
        exponential_base: float = 2.0,
        jitter: bool = True,
        retry_on_exceptions: tuple[type, ...] = (Exception,),
        retry_on_status_codes: tuple[int, ...] = (429, 500, 502, 503, 504),
    ):
        """Initialize retry configuration.

        Args:
            max_attempts: Maximum number of retry attempts
            base_delay: Base delay in seconds before first retry
            max_delay: Maximum delay between retries
            exponential_base: Base for exponential backoff calculation
            jitter: Whether to add random jitter to delays
            retry_on_exceptions: Exception types that should trigger retry
            retry_on_status_codes: HTTP status codes that should trigger retry

        """
        self.max_attempts = max_attempts
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.exponential_base = exponential_base
        self.jitter = jitter
        self.retry_on_exceptions = retry_on_exceptions
        self.retry_on_status_codes = retry_on_status_codes

    def should_retry(
        self, attempt: int, exception: Exception = None, status_code: int = None
    ) -> bool:
        """Determine if operation should be retried.

        Args:
            attempt: Current attempt number (0-based)
            exception: Exception that occurred (if any)
            status_code: HTTP status code (if applicable)

        Returns:
            True if operation should be retried

        """
        if attempt >= self.max_attempts:
            return False

        if exception and isinstance(exception, self.retry_on_exceptions):
            return True

        if status_code and status_code in self.retry_on_status_codes:
            return True

        return False

    def calculate_delay(self, attempt: int) -> float:
        """Calculate delay before retry attempt.

        Args:
            attempt: Current attempt number (0-based)

        Returns:
            Delay in seconds

        """
        delay = self.base_delay * (self.exponential_base**attempt)
        delay = min(delay, self.max_delay)

        if self.jitter:
            # Add ±25% jitter
            jitter_range = delay * 0.25
            delay += random.uniform(-jitter_range, jitter_range)

        return max(0, delay)


class RetryHandler:
    """Handles retry logic with various strategies."""

    def __init__(self):
        """Initialize retry handler."""
        # Service-specific retry configurations
        self.service_configs = {
            "google_ads": RetryConfig(
                max_attempts=5,
                base_delay=2.0,
                max_delay=120.0,
                retry_on_status_codes=(429, 500, 502, 503, 504),
            ),
            "facebook_ads": RetryConfig(
                max_attempts=3,
                base_delay=1.0,
                max_delay=60.0,
                retry_on_status_codes=(429, 500, 502, 503, 504, 400),
            ),
            "ghl": RetryConfig(
                max_attempts=4,
                base_delay=1.5,
                max_delay=90.0,
                retry_on_status_codes=(429, 500, 502, 503, 504),
            ),
            "default": RetryConfig(),
        }

        logger.info("Retry handler initialized")

    async def execute_with_retry(
        self,
        func: Callable,
        service_name: str = "default",
        config: Optional[RetryConfig] = None,
        *args,
        **kwargs,
    ) -> Any:
        """Execute function with retry logic.

        Args:
            func: Function to execute
            service_name: Name of service for config lookup
            config: Optional custom retry configuration
            *args: Arguments to pass to function
            **kwargs: Keyword arguments to pass to function

        Returns:
            Function result

        Raises:
            Exception: Final exception after all retries exhausted

        """
        retry_config = config or self.service_configs.get(
            service_name, self.service_configs["default"]
        )

        last_exception = None
        attempt = 0

        while attempt <= retry_config.max_attempts:
            try:
                if asyncio.iscoroutinefunction(func):
                    result = await func(*args, **kwargs)
                else:
                    result = func(*args, **kwargs)

                # Check if result indicates failure (for API responses)
                if self._should_retry_on_result(result, retry_config):
                    raise Exception("API returned retryable error")

                logger.debug(f"Operation succeeded on attempt {attempt + 1}")
                return result

            except Exception as e:
                last_exception = e
                
                # Check if this exception should trigger a retry
                if not retry_config.should_retry(attempt, exception=e):
                    logger.error(f"Operation failed permanently: {e}")
                    raise e

                if attempt < retry_config.max_attempts:
                    delay = retry_config.calculate_delay(attempt)
                    logger.warning(
                        f"Operation failed on attempt {attempt + 1}, "
                        f"retrying in {delay:.2f}s: {e}"
                    )
                    await asyncio.sleep(delay)
                
                attempt += 1

        # All retries exhausted
        logger.error(f"All retry attempts exhausted for {service_name}")
        raise last_exception

    def _should_retry_on_result(
        self, result: Any, config: RetryConfig
    ) -> bool:
        """Check if result indicates a retryable failure.

        Args:
            result: Function result to check
            config: Retry configuration

        Returns:
            True if result indicates retryable failure

        """
        # Check for common API response patterns
        if isinstance(result, dict):
            # Check status code in response
            status_code = result.get("status_code")
            if status_code and status_code in config.retry_on_status_codes:
                return True

            # Check success flag
            if "success" in result and not result["success"]:
                error = result.get("error", "")
                # Retry on rate limit or server errors
                if any(
                    keyword in str(error).lower()
                    for keyword in ["rate limit", "server error", "timeout"]
                ):
                    return True

        return False

    async def execute_with_circuit_breaker(
        self,
        func: Callable,
        service_name: str,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
        *args,
        **kwargs,
    ) -> Any:
        """Execute function with circuit breaker pattern.

        Args:
            func: Function to execute
            service_name: Name of service
            failure_threshold: Number of failures before opening circuit
            recovery_timeout: Time to wait before attempting recovery
            *args: Arguments to pass to function
            **kwargs: Keyword arguments to pass to function

        Returns:
            Function result

        Raises:
            Exception: If circuit is open or function fails

        """
        circuit_key = f"circuit_{service_name}"
        
        # Get circuit state (in production, this would use Redis or similar)
        circuit_state = getattr(self, circuit_key, {
            "state": "closed",  # closed, open, half_open
            "failure_count": 0,
            "last_failure": None,
        })

        # Check if circuit is open
        if circuit_state["state"] == "open":
            if (
                circuit_state["last_failure"] and
                time.time() - circuit_state["last_failure"] > recovery_timeout
            ):
                # Try to recover - move to half-open state
                circuit_state["state"] = "half_open"
                logger.info(f"Circuit breaker for {service_name} moved to half-open")
            else:
                raise Exception(f"Circuit breaker open for {service_name}")

        try:
            result = await self.execute_with_retry(func, service_name, *args, **kwargs)
            
            # Success - reset circuit if it was half-open
            if circuit_state["state"] == "half_open":
                circuit_state["state"] = "closed"
                circuit_state["failure_count"] = 0
                logger.info(f"Circuit breaker for {service_name} recovered")
                
            return result

        except Exception as e:
            # Handle failure
            circuit_state["failure_count"] += 1
            circuit_state["last_failure"] = time.time()

            # Open circuit if threshold exceeded
            if circuit_state["failure_count"] >= failure_threshold:
                circuit_state["state"] = "open"
                logger.warning(
                    f"Circuit breaker opened for {service_name} "
                    f"after {failure_threshold} failures"
                )

            # Store circuit state
            setattr(self, circuit_key, circuit_state)
            raise e

    def configure_service(
        self, service_name: str, config: RetryConfig
    ) -> None:
        """Configure retry behavior for a service.

        Args:
            service_name: Name of service
            config: Retry configuration

        """
        self.service_configs[service_name] = config
        logger.info(f"Configured retry handler for {service_name}")

    def get_service_config(self, service_name: str) -> RetryConfig:
        """Get retry configuration for a service.

        Args:
            service_name: Name of service

        Returns:
            Retry configuration

        """
        return self.service_configs.get(
            service_name, self.service_configs["default"]
        )

    def get_all_configs(self) -> dict[str, RetryConfig]:
        """Get all service configurations.

        Returns:
            Dictionary of all configurations

        """
        return dict(self.service_configs)


# Convenience decorators
def retry(
    service_name: str = "default",
    max_attempts: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
):
    """Decorator for automatic retry functionality.

    Args:
        service_name: Name of service for config lookup
        max_attempts: Maximum retry attempts
        base_delay: Base delay between retries
        max_delay: Maximum delay between retries

    Returns:
        Decorated function with retry logic

    """
    def decorator(func: Callable) -> Callable:
        async def wrapper(*args, **kwargs):
            handler = RetryHandler()
            config = RetryConfig(
                max_attempts=max_attempts,
                base_delay=base_delay,
                max_delay=max_delay,
            )
            return await handler.execute_with_retry(
                func, service_name, config, *args, **kwargs
            )
        return wrapper
    return decorator


# Global retry handler instance
retry_handler = RetryHandler()


async def get_retry_handler() -> RetryHandler:
    """Get the global retry handler instance.

    Returns:
        Global retry handler

    """
    return retry_handler