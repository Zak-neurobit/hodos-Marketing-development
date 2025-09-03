"""TracingMixin for AI Agent Integration.

Provides automatic tracing for all agent operations with business context.
"""

import asyncio
import inspect
import json
import logging
from contextlib import asynccontextmanager
from datetime import datetime
from functools import wraps
from typing import Any, Callable, Dict, List, Optional, Union

from backend.core.tracing import add_business_context, get_tracer, set_span_attributes
from opentelemetry import trace
from opentelemetry.semconv.trace import SpanAttributes
from opentelemetry.trace.status import Status, StatusCode

logger = logging.getLogger(__name__)


class TracingMixin:
    """Mixin class to add distributed tracing capabilities to AI agents

    This mixin provides:
    - Automatic span creation for agent execution
    - Business context propagation (campaign_id, user_id, platform)
    - Child spans for major operations
    - Error tracking and span status management
    - Performance metrics collection
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Tracing configuration
        self._tracer = None
        self._agent_type = getattr(self, "agent_type", self.__class__.__name__)
        self._trace_enabled = True

        # Business context that gets propagated to all spans
        self._business_context = {}

        # Performance tracking
        self._operation_metrics = {
            "total_operations": 0,
            "successful_operations": 0,
            "failed_operations": 0,
            "average_duration_ms": 0.0,
        }

    @property
    def tracer(self) -> trace.Tracer:
        """Get tracer instance for this agent."""
        if self._tracer is None:
            tracer_name = f"hodos.agents.{self._agent_type.lower()}"
            try:
                self._tracer = get_tracer(tracer_name)
            except RuntimeError:
                # Tracing not initialized, return no-op tracer
                logger.warning(f"Tracing not initialized for agent {self._agent_type}")
                self._tracer = trace.NoOpTracer()
        return self._tracer

    def set_business_context(
        self,
        user_id: str | None = None,
        campaign_id: Optional[str] = None,
        platform: Optional[str] = None,
        organization_id: Optional[str] = None,
        **additional_context,
    ):
        """Set business context that will be added to all spans."""
        context = {}

        if user_id:
            context["user_id"] = user_id
        if campaign_id:
            context["campaign_id"] = campaign_id
        if platform:
            context["platform"] = platform
        if organization_id:
            context["organization_id"] = organization_id

        # Add any additional context
        context.update(additional_context)

        self._business_context.update(context)
        logger.debug(f"Updated business context for {self._agent_type}: {context}")

    def trace_agent_operation(
        self,
        operation_name: str,
        attributes: Dict[str, Any] | None = None,
        record_input: bool = True,
        record_output: bool = True,
        max_input_length: int = 1000,
        max_output_length: int = 1000,
    ):
        """Decorator to trace agent operations with business context

        Args:
            operation_name: Name of the operation for span naming
            attributes: Additional attributes to add to the span
            record_input: Whether to record input parameters
            record_output: Whether to record output results
            max_input_length: Maximum length of input to record
            max_output_length: Maximum length of output to record

        """

        def decorator(func: Callable):
            @wraps(func)
            async def async_wrapper(*args, **kwargs):
                if not self._trace_enabled:
                    if asyncio.iscoroutinefunction(func):
                        return await func(*args, **kwargs)
                    return func(*args, **kwargs)

                span_name = f"{self._agent_type}.{operation_name}"

                with self.tracer.start_as_current_span(span_name) as span:
                    try:
                        # Set basic agent attributes
                        span.set_attribute("agent.type", self._agent_type)
                        span.set_attribute("agent.operation", operation_name)
                        span.set_attribute(
                            "agent.version",
                            getattr(self, "version", "1.0.0"),
                        )

                        # Add business context
                        add_business_context(
                            span,
                            user_id=self._business_context.get("user_id"),
                            campaign_id=self._business_context.get("campaign_id"),
                            platform=self._business_context.get("platform"),
                            organization_id=self._business_context.get(
                                "organization_id",
                            ),
                        )

                        # Add custom attributes
                        if attributes:
                            set_span_attributes(span, attributes)

                        # Record input parameters
                        if record_input and (args or kwargs):
                            input_data = self._serialize_input(
                                args,
                                kwargs,
                                max_input_length,
                            )
                            if input_data:
                                span.set_attribute("agent.input", input_data)

                        # Execute the function
                        start_time = datetime.utcnow()

                        if asyncio.iscoroutinefunction(func):
                            result = await func(*args, **kwargs)
                        else:
                            result = func(*args, **kwargs)

                        # Calculate duration
                        duration_ms = (
                            datetime.utcnow() - start_time
                        ).total_seconds() * 1000
                        span.set_attribute("agent.duration_ms", duration_ms)

                        # Record output
                        if record_output and result is not None:
                            output_data = self._serialize_output(
                                result,
                                max_output_length,
                            )
                            if output_data:
                                span.set_attribute("agent.output", output_data)

                        # Update metrics
                        self._update_operation_metrics(duration_ms, success=True)

                        # Set span status
                        span.set_status(Status(StatusCode.OK))
                        span.set_attribute("agent.status", "success")

                        return result

                    except Exception as e:
                        # Record exception details
                        span.record_exception(e)
                        span.set_status(Status(StatusCode.ERROR, str(e)))
                        span.set_attribute("agent.status", "error")
                        span.set_attribute("agent.error_type", e.__class__.__name__)

                        # Update metrics
                        self._update_operation_metrics(0, success=False)

                        logger.error(
                            f"Error in {self._agent_type}.{operation_name}: {e}",
                        )
                        raise

            @wraps(func)
            def sync_wrapper(*args, **kwargs):
                if not self._trace_enabled:
                    return func(*args, **kwargs)

                span_name = f"{self._agent_type}.{operation_name}"

                with self.tracer.start_as_current_span(span_name) as span:
                    try:
                        # Set basic agent attributes
                        span.set_attribute("agent.type", self._agent_type)
                        span.set_attribute("agent.operation", operation_name)
                        span.set_attribute(
                            "agent.version",
                            getattr(self, "version", "1.0.0"),
                        )

                        # Add business context
                        add_business_context(
                            span,
                            user_id=self._business_context.get("user_id"),
                            campaign_id=self._business_context.get("campaign_id"),
                            platform=self._business_context.get("platform"),
                            organization_id=self._business_context.get(
                                "organization_id",
                            ),
                        )

                        # Add custom attributes
                        if attributes:
                            set_span_attributes(span, attributes)

                        # Record input parameters
                        if record_input and (args or kwargs):
                            input_data = self._serialize_input(
                                args,
                                kwargs,
                                max_input_length,
                            )
                            if input_data:
                                span.set_attribute("agent.input", input_data)

                        # Execute the function
                        start_time = datetime.utcnow()
                        result = func(*args, **kwargs)

                        # Calculate duration
                        duration_ms = (
                            datetime.utcnow() - start_time
                        ).total_seconds() * 1000
                        span.set_attribute("agent.duration_ms", duration_ms)

                        # Record output
                        if record_output and result is not None:
                            output_data = self._serialize_output(
                                result,
                                max_output_length,
                            )
                            if output_data:
                                span.set_attribute("agent.output", output_data)

                        # Update metrics
                        self._update_operation_metrics(duration_ms, success=True)

                        # Set span status
                        span.set_status(Status(StatusCode.OK))
                        span.set_attribute("agent.status", "success")

                        return result

                    except Exception as e:
                        # Record exception details
                        span.record_exception(e)
                        span.set_status(Status(StatusCode.ERROR, str(e)))
                        span.set_attribute("agent.status", "error")
                        span.set_attribute("agent.error_type", e.__class__.__name__)

                        # Update metrics
                        self._update_operation_metrics(0, success=False)

                        logger.error(
                            f"Error in {self._agent_type}.{operation_name}: {e}",
                        )
                        raise

            # Return appropriate wrapper
            if asyncio.iscoroutinefunction(func):
                return async_wrapper
            else:
                return sync_wrapper

        return decorator

    @asynccontextmanager
    async def trace_sub_operation(
        self, operation_name: str, attributes: Dict[str, Any] | None = None
    ):
        """Context manager for tracing sub-operations within an agent"""
        if not self._trace_enabled:
            yield None
            return

        span_name = f"{self._agent_type}.{operation_name}"

        with self.tracer.start_as_current_span(span_name) as span:
            try:
                # Set basic attributes
                span.set_attribute("agent.type", self._agent_type)
                span.set_attribute("agent.sub_operation", operation_name)

                # Add business context
                add_business_context(
                    span,
                    user_id=self._business_context.get("user_id"),
                    campaign_id=self._business_context.get("campaign_id"),
                    platform=self._business_context.get("platform"),
                    organization_id=self._business_context.get("organization_id"),
                )

                # Add custom attributes
                if attributes:
                    set_span_attributes(span, attributes)

                yield span

                # Mark as successful if no exception
                span.set_status(Status(StatusCode.OK))

            except Exception as e:
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, str(e)))
                raise

    def trace_external_api_call(
        self,
        api_name: str,
        endpoint: str,
        method: str = "GET",
        attributes: Dict[str, Any] | None = None,
    ):
        """
        Decorator to trace external API calls from agents

        Args:
            api_name: Name of the external API (e.g., "google_ads", "facebook")
            endpoint: API endpoint being called
            method: HTTP method
            attributes: Additional attributes

        """

        def decorator(func: Callable):
            @wraps(func)
            async def async_wrapper(*args, **kwargs):
                if not self._trace_enabled:
                    if asyncio.iscoroutinefunction(func):
                        return await func(*args, **kwargs)
                    return func(*args, **kwargs)

                span_name = f"{self._agent_type}.external_api.{api_name}"

                with self.tracer.start_as_current_span(span_name) as span:
                    try:
                        # Set API call attributes
                        span.set_attribute("agent.type", self._agent_type)
                        span.set_attribute("http.method", method)
                        span.set_attribute("http.url", endpoint)
                        span.set_attribute("external_api.name", api_name)
                        span.set_attribute(SpanAttributes.HTTP_METHOD, method)
                        span.set_attribute(SpanAttributes.HTTP_URL, endpoint)

                        # Add business context
                        add_business_context(
                            span,
                            user_id=self._business_context.get("user_id"),
                            campaign_id=self._business_context.get("campaign_id"),
                            platform=self._business_context.get("platform"),
                            organization_id=self._business_context.get(
                                "organization_id",
                            ),
                        )

                        # Add custom attributes
                        if attributes:
                            set_span_attributes(span, attributes)

                        # Execute the API call
                        if asyncio.iscoroutinefunction(func):
                            result = await func(*args, **kwargs)
                        else:
                            result = func(*args, **kwargs)

                        span.set_status(Status(StatusCode.OK))
                        return result

                    except Exception as e:
                        span.record_exception(e)
                        span.set_status(Status(StatusCode.ERROR, str(e)))
                        span.set_attribute("external_api.error", str(e))
                        raise

            @wraps(func)
            def sync_wrapper(*args, **kwargs):
                if not self._trace_enabled:
                    return func(*args, **kwargs)

                span_name = f"{self._agent_type}.external_api.{api_name}"

                with self.tracer.start_as_current_span(span_name) as span:
                    try:
                        # Set API call attributes
                        span.set_attribute("agent.type", self._agent_type)
                        span.set_attribute("http.method", method)
                        span.set_attribute("http.url", endpoint)
                        span.set_attribute("external_api.name", api_name)
                        span.set_attribute(SpanAttributes.HTTP_METHOD, method)
                        span.set_attribute(SpanAttributes.HTTP_URL, endpoint)

                        # Add business context
                        add_business_context(
                            span,
                            user_id=self._business_context.get("user_id"),
                            campaign_id=self._business_context.get("campaign_id"),
                            platform=self._business_context.get("platform"),
                            organization_id=self._business_context.get(
                                "organization_id",
                            ),
                        )

                        # Add custom attributes
                        if attributes:
                            set_span_attributes(span, attributes)

                        # Execute the API call
                        result = func(*args, **kwargs)

                        span.set_status(Status(StatusCode.OK))
                        return result

                    except Exception as e:
                        span.record_exception(e)
                        span.set_status(Status(StatusCode.ERROR, str(e)))
                        span.set_attribute("external_api.error", str(e))
                        raise

            # Return appropriate wrapper
            if asyncio.iscoroutinefunction(func):
                return async_wrapper
            else:
                return sync_wrapper

        return decorator

    def _serialize_input(
        self,
        args: tuple,
        kwargs: dict,
        max_length: int,
    ) -> Optional[str]:
        """Serialize function input for tracing (safely)"""
        try:
            # Skip 'self' argument for instance methods
            serializable_args = (
                args[1:] if args and hasattr(args[0], "__dict__") else args
            )

            input_data = {
                "args": self._make_serializable(serializable_args),
                "kwargs": self._make_serializable(kwargs),
            }

            serialized = json.dumps(input_data, default=str)

            # Truncate if too long
            if len(serialized) > max_length:
                return serialized[:max_length] + "...[TRUNCATED]"

            return serialized

        except Exception as e:
            logger.debug(f"Failed to serialize input for tracing: {e}")
            return f"<serialization_error: {type(e).__name__}>"

    def _serialize_output(self, result: Any, max_length: int) -> str | None:
        """Serialize function output for tracing (safely)"""
        try:
            serializable_result = self._make_serializable(result)
            serialized = json.dumps(serializable_result, default=str)

            # Truncate if too long
            if len(serialized) > max_length:
                return serialized[:max_length] + "...[TRUNCATED]"

            return serialized

        except Exception as e:
            logger.debug(f"Failed to serialize output for tracing: {e}")
            return f"<serialization_error: {type(e).__name__}>"

    def _make_serializable(self, obj: Any) -> Any:
        """Convert objects to JSON-serializable format."""
        if obj is None or isinstance(obj, (str, int, float, bool)):
            return obj
        elif isinstance(obj, dict):
            return {k: self._make_serializable(v) for k, v in obj.items()}
        elif isinstance(obj, list | tuple):
            return [self._make_serializable(item) for item in obj]
        elif hasattr(obj, "__dict__"):
            return {
                "_type": obj.__class__.__name__,
                **{
                    k: self._make_serializable(v)
                    for k, v in obj.__dict__.items()
                    if not k.startswith("_")
                },
            }
        else:
            return str(obj)

    def _update_operation_metrics(self, duration_ms: float, success: bool):
        """Update operation metrics for monitoring."""
        self._operation_metrics["total_operations"] += 1

        if success:
            self._operation_metrics["successful_operations"] += 1
        else:
            self._operation_metrics["failed_operations"] += 1

        # Update average duration (exponential moving average)
        if duration_ms > 0:
            current_avg = self._operation_metrics["average_duration_ms"]
            alpha = 0.1  # Smoothing factor
            self._operation_metrics["average_duration_ms"] = (
                alpha * duration_ms + (1 - alpha) * current_avg
            )

    def get_tracing_metrics(self) -> dict[str, Any]:
        """Get tracing metrics for this agent"""
        return {
            "agent_type": self._agent_type,
            "tracing_enabled": self._trace_enabled,
            "business_context": self._business_context.copy(),
            "metrics": self._operation_metrics.copy(),
        }

    def enable_tracing(self):
        """Enable tracing for this agent."""
        self._trace_enabled = True
        logger.info(f"Tracing enabled for {self._agent_type}")

    def disable_tracing(self):
        """Disable tracing for this agent."""
        self._trace_enabled = False
        logger.info(f"Tracing disabled for {self._agent_type}")


def trace_agent_method(
    operation_name: str | None = None,
    attributes: Optional[Dict[str, Any]] = None,
    **trace_kwargs,
):
    """Standalone decorator for tracing agent methods
    Can be used on classes that don't inherit from TracingMixin
    """

    def decorator(func: Callable):
        @wraps(func)
        async def async_wrapper(self, *args, **kwargs):
            # Try to use TracingMixin if available
            if hasattr(self, "trace_agent_operation"):
                decorated_func = self.trace_agent_operation(
                    operation_name or func.__name__,
                    attributes,
                    **trace_kwargs,
                )(func)
                return await decorated_func(self, *args, **kwargs)

            # Fallback to basic tracing
            tracer = get_tracer(f"hodos.agents.{self.__class__.__name__.lower()}")
            span_name = f"{self.__class__.__name__}.{operation_name or func.__name__}"

            with tracer.start_as_current_span(span_name) as span:
                try:
                    span.set_attribute("agent.type", self.__class__.__name__)
                    if attributes:
                        set_span_attributes(span, attributes)

                    result = await func(self, *args, **kwargs)
                    span.set_status(Status(StatusCode.OK))
                    return result

                except Exception as e:
                    span.record_exception(e)
                    span.set_status(Status(StatusCode.ERROR, str(e)))
                    raise

        @wraps(func)
        def sync_wrapper(self, *args, **kwargs):
            # Try to use TracingMixin if available
            if hasattr(self, "trace_agent_operation"):
                decorated_func = self.trace_agent_operation(
                    operation_name or func.__name__,
                    attributes,
                    **trace_kwargs,
                )(func)
                return decorated_func(self, *args, **kwargs)

            # Fallback to basic tracing
            tracer = get_tracer(f"hodos.agents.{self.__class__.__name__.lower()}")
            span_name = f"{self.__class__.__name__}.{operation_name or func.__name__}"

            with tracer.start_as_current_span(span_name) as span:
                try:
                    span.set_attribute("agent.type", self.__class__.__name__)
                    if attributes:
                        set_span_attributes(span, attributes)

                    result = func(self, *args, **kwargs)
                    span.set_status(Status(StatusCode.OK))
                    return result

                except Exception as e:
                    span.record_exception(e)
                    span.set_status(Status(StatusCode.ERROR, str(e)))
                    raise

        # Return appropriate wrapper
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper

    return decorator
