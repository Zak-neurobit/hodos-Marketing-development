"""Tracing integration for external service clients.

Provides automatic tracing for Google Ads, Facebook, GHL and other external API calls.
"""

import asyncio
import json
import time
from functools import wraps
from typing import Any, Callable, Optional

import httpx
from opentelemetry import trace
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.semconv.trace import SpanAttributes
from opentelemetry.trace.status import Status, StatusCode

from backend.core.tracing import get_tracer, add_business_context, set_span_attributes


class TracedHTTPXClient:
    """HTTPX client with automatic tracing for external API calls."""
    
    def __init__(
        self,
        service_name: str,
        base_url: Optional[str] = None,
        timeout: float = 30.0,
        **httpx_kwargs,
    ):
        self.service_name = service_name
        self.base_url = base_url
        self._client = httpx.AsyncClient(
            base_url=base_url,
            timeout=timeout,
            **httpx_kwargs,
        )
        self.tracer = get_tracer(f"hodos.external.{service_name}")
    
    async def request(
        self,
        method: str,
        url: str,
        business_context: Optional[dict] = None,
        **kwargs,
    ) -> httpx.Response:
        """Make HTTP request with automatic tracing."""
        span_name = f"{self.service_name}.{method.lower()}_request"
        
        with self.tracer.start_as_current_span(span_name) as span:
            try:
                # Set HTTP attributes
                full_url = f"{self.base_url}{url}" if self.base_url and not url.startswith("http") else url
                span.set_attribute(SpanAttributes.HTTP_METHOD, method.upper())
                span.set_attribute(SpanAttributes.HTTP_URL, full_url)
                span.set_attribute("external_service.name", self.service_name)
                
                # Add business context
                if business_context:
                    add_business_context(
                        span,
                        user_id=business_context.get("user_id"),
                        campaign_id=business_context.get("campaign_id"),
                        platform=business_context.get("platform"),
                        organization_id=business_context.get("organization_id"),
                    )
                
                # Record request details
                if "json" in kwargs and kwargs["json"]:
                    try:
                        request_body = json.dumps(kwargs["json"])
                        if len(request_body) <= 1000:
                            span.set_attribute("http.request.body", request_body)
                        else:
                            span.set_attribute("http.request.body_size", len(request_body))
                    except Exception:
                        pass
                
                # Make the request
                start_time = time.time()
                response = await self._client.request(method, url, **kwargs)
                duration_ms = (time.time() - start_time) * 1000
                
                # Record response details
                span.set_attribute(SpanAttributes.HTTP_STATUS_CODE, response.status_code)
                span.set_attribute("http.response.duration_ms", duration_ms)
                span.set_attribute("http.response.size", len(response.content))
                
                # Record response body for small responses
                if response.headers.get("content-type", "").startswith("application/json"):
                    try:
                        response_text = response.text
                        if len(response_text) <= 1000:
                            span.set_attribute("http.response.body", response_text)
                    except Exception:
                        pass
                
                # Set status based on HTTP response
                if response.status_code >= 400:
                    span.set_status(Status(StatusCode.ERROR, f"HTTP {response.status_code}"))
                    span.set_attribute("error", True)
                    span.set_attribute("error.type", "http_error")
                    span.set_attribute("error.message", f"HTTP {response.status_code}")
                else:
                    span.set_status(Status(StatusCode.OK))
                
                # Performance warnings
                if duration_ms > 5000:
                    span.set_attribute("performance.slow_request", True)
                if duration_ms > 10000:
                    span.set_attribute("performance.very_slow_request", True)
                
                return response
                
            except Exception as e:
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, str(e)))
                span.set_attribute("error", True)
                span.set_attribute("error.type", e.__class__.__name__)
                span.set_attribute("error.message", str(e))
                raise
    
    async def get(self, url: str, business_context: Optional[dict] = None, **kwargs) -> httpx.Response:
        """Make GET request with tracing."""
        return await self.request("GET", url, business_context, **kwargs)
    
    async def post(self, url: str, business_context: Optional[dict] = None, **kwargs) -> httpx.Response:
        """Make POST request with tracing."""
        return await self.request("POST", url, business_context, **kwargs)
    
    async def put(self, url: str, business_context: Optional[dict] = None, **kwargs) -> httpx.Response:
        """Make PUT request with tracing."""
        return await self.request("PUT", url, business_context, **kwargs)
    
    async def delete(self, url: str, business_context: Optional[dict] = None, **kwargs) -> httpx.Response:
        """Make DELETE request with tracing."""
        return await self.request("DELETE", url, business_context, **kwargs)
    
    async def close(self):
        """Close the HTTP client."""
        await self._client.aclose()
    
    async def __aenter__(self):
        """Async context manager entry."""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()


def trace_external_api_call(
    service_name: str,
    operation: str,
    endpoint: Optional[str] = None,
    record_args: bool = True,
    record_result: bool = True,
):
    """Decorator to trace external API calls.
    
    Args:
        service_name: Name of the external service (e.g., "google_ads", "facebook")
        operation: Operation name (e.g., "create_campaign", "get_insights")
        endpoint: Optional API endpoint URL
        record_args: Whether to record function arguments
        record_result: Whether to record function result
    """
    def decorator(func: Callable):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            tracer = get_tracer(f"hodos.external.{service_name}")
            span_name = f"{service_name}.{operation}"
            
            with tracer.start_as_current_span(span_name) as span:
                try:
                    # Set basic attributes
                    span.set_attribute("external_service.name", service_name)
                    span.set_attribute("external_service.operation", operation)
                    
                    if endpoint:
                        span.set_attribute("external_service.endpoint", endpoint)
                    
                    # Extract business context from method arguments
                    business_context = _extract_business_context_from_args(args, kwargs)
                    if business_context:
                        add_business_context(span, **business_context)
                    
                    # Record arguments
                    if record_args:
                        _record_function_args(span, args, kwargs)
                    
                    # Execute function
                    start_time = time.time()
                    
                    if asyncio.iscoroutinefunction(func):
                        result = await func(*args, **kwargs)
                    else:
                        result = func(*args, **kwargs)
                    
                    duration_ms = (time.time() - start_time) * 1000
                    span.set_attribute("external_service.duration_ms", duration_ms)
                    
                    # Record result
                    if record_result:
                        _record_function_result(span, result)
                    
                    # Performance tracking
                    if duration_ms > 1000:
                        span.set_attribute("performance.slow_operation", True)
                    if duration_ms > 5000:
                        span.set_attribute("performance.very_slow_operation", True)
                    
                    span.set_status(Status(StatusCode.OK))
                    return result
                    
                except Exception as e:
                    span.record_exception(e)
                    span.set_status(Status(StatusCode.ERROR, str(e)))
                    span.set_attribute("error", True)
                    span.set_attribute("error.type", e.__class__.__name__)
                    span.set_attribute("error.message", str(e))
                    raise
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            tracer = get_tracer(f"hodos.external.{service_name}")
            span_name = f"{service_name}.{operation}"
            
            with tracer.start_as_current_span(span_name) as span:
                try:
                    # Set basic attributes
                    span.set_attribute("external_service.name", service_name)
                    span.set_attribute("external_service.operation", operation)
                    
                    if endpoint:
                        span.set_attribute("external_service.endpoint", endpoint)
                    
                    # Extract business context from method arguments
                    business_context = _extract_business_context_from_args(args, kwargs)
                    if business_context:
                        add_business_context(span, **business_context)
                    
                    # Record arguments
                    if record_args:
                        _record_function_args(span, args, kwargs)
                    
                    # Execute function
                    start_time = time.time()
                    result = func(*args, **kwargs)
                    duration_ms = (time.time() - start_time) * 1000
                    span.set_attribute("external_service.duration_ms", duration_ms)
                    
                    # Record result
                    if record_result:
                        _record_function_result(span, result)
                    
                    # Performance tracking
                    if duration_ms > 1000:
                        span.set_attribute("performance.slow_operation", True)
                    if duration_ms > 5000:
                        span.set_attribute("performance.very_slow_operation", True)
                    
                    span.set_status(Status(StatusCode.OK))
                    return result
                    
                except Exception as e:
                    span.record_exception(e)
                    span.set_status(Status(StatusCode.ERROR, str(e)))
                    span.set_attribute("error", True)
                    span.set_attribute("error.type", e.__class__.__name__)
                    span.set_attribute("error.message", str(e))
                    raise
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


def _extract_business_context_from_args(args: tuple, kwargs: dict) -> dict:
    """Extract business context from function arguments."""
    context = {}
    
    # Look for common business context parameters
    for key in ["user_id", "campaign_id", "platform", "organization_id", "customer_id"]:
        if key in kwargs and kwargs[key]:
            if key == "customer_id":
                context["customer_id"] = str(kwargs[key])
            else:
                context[key] = str(kwargs[key])
    
    # Check if first arg is an integration object with business context
    if args and hasattr(args[0], "__dict__"):
        obj = args[0]
        for attr in ["user_id", "organization_id", "platform"]:
            if hasattr(obj, attr) and getattr(obj, attr):
                context[attr] = str(getattr(obj, attr))
    
    return context


def _record_function_args(span: trace.Span, args: tuple, kwargs: dict):
    """Record function arguments in span (safely)."""
    try:
        # Skip self parameter and sensitive data
        safe_kwargs = {}
        sensitive_keys = {"password", "token", "secret", "key", "refresh_token", "access_token"}
        
        for key, value in kwargs.items():
            if key.lower() not in sensitive_keys:
                if isinstance(value, (str, int, float, bool)) and len(str(value)) <= 100:
                    safe_kwargs[key] = value
                elif isinstance(value, dict):
                    safe_kwargs[key] = {"_type": "dict", "_keys": list(value.keys())}
                elif isinstance(value, list):
                    safe_kwargs[key] = {"_type": "list", "_length": len(value)}
                else:
                    safe_kwargs[key] = {"_type": type(value).__name__}
        
        if safe_kwargs:
            span.set_attribute("function.args", json.dumps(safe_kwargs, default=str)[:1000])
    
    except Exception as e:
        span.set_attribute("function.args_error", str(e))


def _record_function_result(span: trace.Span, result: Any):
    """Record function result in span (safely)."""
    try:
        if result is None:
            span.set_attribute("function.result", "null")
        elif isinstance(result, (str, int, float, bool)):
            result_str = str(result)
            if len(result_str) <= 500:
                span.set_attribute("function.result", result_str)
            else:
                span.set_attribute("function.result", f"<truncated, length: {len(result_str)}>")
        elif isinstance(result, dict):
            result_str = json.dumps(result, default=str)
            if len(result_str) <= 1000:
                span.set_attribute("function.result", result_str)
            else:
                span.set_attribute("function.result", f"<dict with {len(result)} keys>")
        elif isinstance(result, list):
            span.set_attribute("function.result", f"<list with {len(result)} items>")
        else:
            span.set_attribute("function.result", f"<{type(result).__name__}>")
    
    except Exception as e:
        span.set_attribute("function.result_error", str(e))


class GoogleAdsTracingMixin:
    """Mixin for Google Ads service with tracing."""
    
    @trace_external_api_call("google_ads", "get_customer_accounts")
    async def get_customer_accounts(self, integration, **kwargs):
        """Traced version of get_customer_accounts."""
        return await super().get_customer_accounts(integration, **kwargs)
    
    @trace_external_api_call("google_ads", "create_campaign")
    async def create_campaign(self, integration, customer_id, campaign, **kwargs):
        """Traced version of create_campaign."""
        return await super().create_campaign(integration, customer_id, campaign, **kwargs)
    
    @trace_external_api_call("google_ads", "create_ad_group")
    async def create_ad_group(self, integration, customer_id, adset, **kwargs):
        """Traced version of create_ad_group."""
        return await super().create_ad_group(integration, customer_id, adset, **kwargs)


class FacebookAdsTracingMixin:
    """Mixin for Facebook Ads service with tracing."""
    
    @trace_external_api_call("facebook_ads", "get_ad_accounts")
    async def get_ad_accounts(self, integration, **kwargs):
        """Traced version of get_ad_accounts."""
        return await super().get_ad_accounts(integration, **kwargs)
    
    @trace_external_api_call("facebook_ads", "create_campaign")
    async def create_campaign(self, integration, account_id, campaign, **kwargs):
        """Traced version of create_campaign."""
        return await super().create_campaign(integration, account_id, campaign, **kwargs)
    
    @trace_external_api_call("facebook_ads", "get_insights")
    async def get_insights(self, integration, account_id, params, **kwargs):
        """Traced version of get_insights."""
        return await super().get_insights(integration, account_id, params, **kwargs)


class GHLTracingMixin:
    """Mixin for GoHighLevel service with tracing."""
    
    @trace_external_api_call("gohighlevel", "get_contacts")
    async def get_contacts(self, params, **kwargs):
        """Traced version of get_contacts."""
        return await super().get_contacts(params, **kwargs)
    
    @trace_external_api_call("gohighlevel", "create_contact")
    async def create_contact(self, contact_data, **kwargs):
        """Traced version of create_contact."""
        return await super().create_contact(contact_data, **kwargs)
    
    @trace_external_api_call("gohighlevel", "send_sms")
    async def send_sms(self, phone, message, **kwargs):
        """Traced version of send_sms."""
        return await super().send_sms(phone, message, **kwargs)


def setup_external_service_tracing():
    """Initialize tracing for external services."""
    # Instrument HTTPX automatically
    HTTPXClientInstrumentor().instrument()
    
    # Add custom instrumentation for specific services
    # This will be called during application startup