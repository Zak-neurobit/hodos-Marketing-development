"""FastAPI OpenTelemetry Tracing Middleware.

Provides automatic request tracing with trace ID propagation and context capture.
"""

import time
import uuid
from typing import Callable, Optional

from fastapi import FastAPI, Request, Response
from opentelemetry import trace, propagate, baggage
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.semconv.trace import SpanAttributes
from opentelemetry.trace.status import Status, StatusCode
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from backend.core.tracing import get_tracer, add_business_context, set_span_attributes


class TracingMiddleware(BaseHTTPMiddleware):
    """Custom tracing middleware for enhanced trace context and business data."""

    def __init__(
        self,
        app: ASGIApp,
        service_name: str = "hodos-marketing-api",
        include_request_body: bool = False,
        include_response_body: bool = False,
        max_body_size: int = 1024,
        exclude_paths: Optional[list[str]] = None,
    ):
        super().__init__(app)
        self.service_name = service_name
        self.include_request_body = include_request_body
        self.include_response_body = include_response_body
        self.max_body_size = max_body_size
        self.exclude_paths = exclude_paths or [
            "/health",
            "/metrics",
            "/favicon.ico",
            "/static",
            "/docs",
            "/redoc",
            "/openapi.json",
        ]

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process HTTP request with tracing."""
        # Skip tracing for excluded paths
        if any(request.url.path.startswith(path) for path in self.exclude_paths):
            return await call_next(request)

        tracer = get_tracer("hodos.api.middleware")
        
        # Extract trace context from headers
        context = propagate.extract(request.headers)
        
        with tracer.start_as_current_span(
            f"{request.method} {request.url.path}",
            context=context,
        ) as span:
            try:
                # Generate trace ID for response header
                trace_id = format(span.get_span_context().trace_id, "032x")
                
                # Set HTTP attributes
                span.set_attribute(SpanAttributes.HTTP_METHOD, request.method)
                span.set_attribute(SpanAttributes.HTTP_URL, str(request.url))
                span.set_attribute(SpanAttributes.HTTP_SCHEME, request.url.scheme)
                span.set_attribute(SpanAttributes.HTTP_HOST, request.url.hostname or "")
                span.set_attribute(SpanAttributes.HTTP_TARGET, request.url.path)
                span.set_attribute("http.user_agent", request.headers.get("user-agent", ""))
                
                # Add request ID
                request_id = request.headers.get("x-request-id", str(uuid.uuid4()))
                span.set_attribute("http.request_id", request_id)
                
                # Add query parameters
                if request.url.query:
                    span.set_attribute("http.query_string", request.url.query)
                
                # Extract user context from headers or token
                await self._add_user_context(request, span)
                
                # Record request body if enabled
                if self.include_request_body and request.method in ("POST", "PUT", "PATCH"):
                    await self._record_request_body(request, span)
                
                # Record start time
                start_time = time.time()
                span.set_attribute("http.request_start_time", start_time)
                
                # Process request
                response = await call_next(request)
                
                # Record response details
                duration_ms = (time.time() - start_time) * 1000
                span.set_attribute("http.response_duration_ms", duration_ms)
                span.set_attribute(SpanAttributes.HTTP_STATUS_CODE, response.status_code)
                
                # Add response headers
                response.headers["x-trace-id"] = trace_id
                response.headers["x-request-id"] = request_id
                
                # Record response body if enabled
                if self.include_response_body:
                    await self._record_response_body(response, span)
                
                # Set span status based on HTTP status
                if response.status_code >= 400:
                    if response.status_code >= 500:
                        span.set_status(Status(StatusCode.ERROR, f"HTTP {response.status_code}"))
                    else:
                        span.set_status(Status(StatusCode.OK))
                        span.set_attribute("http.client_error", True)
                else:
                    span.set_status(Status(StatusCode.OK))
                
                # Add performance metrics
                if duration_ms > 1000:  # Slow request (>1s)
                    span.set_attribute("performance.slow_request", True)
                if duration_ms > 5000:  # Very slow request (>5s)
                    span.set_attribute("performance.very_slow_request", True)
                
                return response
                
            except Exception as e:
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, str(e)))
                span.set_attribute("error", True)
                span.set_attribute("error.message", str(e))
                span.set_attribute("error.type", e.__class__.__name__)
                raise
    
    async def _add_user_context(self, request: Request, span: trace.Span):
        """Extract and add user context to span."""
        try:
            # Extract from Authorization header
            auth_header = request.headers.get("authorization", "")
            if auth_header.startswith("Bearer "):
                span.set_attribute("auth.token_type", "bearer")
            
            # Extract user ID from custom headers
            user_id = request.headers.get("x-user-id")
            if user_id:
                span.set_attribute("user.id", user_id)
            
            # Extract organization context
            org_id = request.headers.get("x-organization-id")
            if org_id:
                span.set_attribute("organization.id", org_id)
            
            # Extract campaign context
            campaign_id = request.headers.get("x-campaign-id")
            if campaign_id:
                span.set_attribute("campaign.id", campaign_id)
            
            # Extract platform context
            platform = request.headers.get("x-platform")
            if platform:
                span.set_attribute("platform", platform)
            
            # Add business context using helper
            add_business_context(
                span,
                user_id=user_id,
                campaign_id=campaign_id,
                platform=platform,
                organization_id=org_id,
            )
            
            # Set baggage for downstream services
            if user_id:
                baggage.set_baggage("user.id", user_id)
            if campaign_id:
                baggage.set_baggage("campaign.id", campaign_id)
            if platform:
                baggage.set_baggage("platform", platform)
                
        except Exception as e:
            # Don't fail request if context extraction fails
            span.set_attribute("context_extraction_error", str(e))
    
    async def _record_request_body(self, request: Request, span: trace.Span):
        """Record request body in span (safely)."""
        try:
            content_type = request.headers.get("content-type", "")
            
            if "application/json" in content_type:
                body = await request.body()
                if len(body) <= self.max_body_size:
                    span.set_attribute("http.request.body", body.decode("utf-8"))
                else:
                    span.set_attribute("http.request.body", f"<truncated, size: {len(body)}>")
            
        except Exception as e:
            span.set_attribute("request_body_error", str(e))
    
    async def _record_response_body(self, response: Response, span: trace.Span):
        """Record response body in span (safely)."""
        try:
            # Only record for JSON responses and small bodies
            content_type = response.headers.get("content-type", "")
            
            if "application/json" in content_type and hasattr(response, "body"):
                body = response.body
                if isinstance(body, bytes) and len(body) <= self.max_body_size:
                    span.set_attribute("http.response.body", body.decode("utf-8"))
                elif isinstance(body, str) and len(body) <= self.max_body_size:
                    span.set_attribute("http.response.body", body)
                
        except Exception as e:
            span.set_attribute("response_body_error", str(e))


class DatabaseTracingMiddleware(BaseHTTPMiddleware):
    """Middleware to add database query tracing context."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Add database tracing context."""
        # Set context for database operations
        with tracer.start_as_current_span("database.transaction") as db_span:
            db_span.set_attribute("db.operation.type", "http_request")
            db_span.set_attribute("db.connection_string.db", "hodos_marketing")
            
            response = await call_next(request)
            return response


def setup_fastapi_tracing(
    app: FastAPI,
    service_name: str = "hodos-marketing-api",
    enable_auto_instrumentation: bool = True,
    middleware_config: Optional[dict] = None,
) -> None:
    """Set up FastAPI tracing with OpenTelemetry.
    
    Args:
        app: FastAPI application instance
        service_name: Name of the service for tracing
        enable_auto_instrumentation: Enable automatic FastAPI instrumentation
        middleware_config: Configuration for custom tracing middleware
    """
    # Configure automatic FastAPI instrumentation
    if enable_auto_instrumentation:
        FastAPIInstrumentor.instrument_app(
            app,
            tracer_provider=trace.get_tracer_provider(),
            excluded_urls="/health,/metrics,/favicon.ico",
        )
    
    # Add custom tracing middleware
    middleware_config = middleware_config or {}
    app.add_middleware(
        TracingMiddleware,
        service_name=service_name,
        **middleware_config,
    )


def add_trace_context_to_response(response: Response, span: trace.Span) -> None:
    """Add tracing context headers to response."""
    trace_id = format(span.get_span_context().trace_id, "032x")
    span_id = format(span.get_span_context().span_id, "016x")
    
    response.headers["x-trace-id"] = trace_id
    response.headers["x-span-id"] = span_id


def extract_business_context_from_request(request: Request) -> dict[str, str]:
    """Extract business context from request headers."""
    context = {}
    
    # Standard business context headers
    if user_id := request.headers.get("x-user-id"):
        context["user_id"] = user_id
    
    if campaign_id := request.headers.get("x-campaign-id"):
        context["campaign_id"] = campaign_id
    
    if platform := request.headers.get("x-platform"):
        context["platform"] = platform
    
    if org_id := request.headers.get("x-organization-id"):
        context["organization_id"] = org_id
    
    # Extract from JWT token if available
    auth_header = request.headers.get("authorization", "")
    if auth_header.startswith("Bearer "):
        try:
            # This would normally decode JWT to extract user context
            # For now, just indicate JWT is present
            context["auth_type"] = "jwt"
        except Exception:
            pass
    
    return context


def propagate_trace_context(headers: dict) -> dict:
    """Propagate current trace context to outgoing requests."""
    # Get current span context
    current_span = trace.get_current_span()
    if current_span and current_span.is_recording():
        # Inject trace context into headers
        propagate.inject(headers)
        
        # Add custom business context from baggage
        user_id = baggage.get_baggage("user.id")
        if user_id:
            headers["x-user-id"] = user_id
            
        campaign_id = baggage.get_baggage("campaign.id")
        if campaign_id:
            headers["x-campaign-id"] = campaign_id
            
        platform = baggage.get_baggage("platform")
        if platform:
            headers["x-platform"] = platform
    
    return headers


def create_child_span_for_external_call(
    api_name: str,
    endpoint: str,
    method: str = "GET",
) -> trace.Span:
    """Create a child span for external API calls."""
    tracer = get_tracer("hodos.api.external")
    
    span = tracer.start_span(f"external_api.{api_name}")
    span.set_attribute("external_api.name", api_name)
    span.set_attribute("http.method", method)
    span.set_attribute("http.url", endpoint)
    span.set_attribute(SpanAttributes.HTTP_METHOD, method)
    span.set_attribute(SpanAttributes.HTTP_URL, endpoint)
    
    return span