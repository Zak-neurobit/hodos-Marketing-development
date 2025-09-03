"""
OpenTelemetry Distributed Tracing Configuration for HODOS Marketing
Provides production-ready tracing with Jaeger backend and minimal performance impact
"""

import os
import logging
from typing import Optional, Dict, Any, List
from functools import wraps
import asyncio
from contextlib import asynccontextmanager

from opentelemetry import trace, baggage, propagate
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.semconv.resource import ResourceAttributes
from opentelemetry.sdk.trace.sampling import TraceIdRatioBased, AlwaysOn, AlwaysOff
from opentelemetry.instrumentation.logging import LoggingInstrumentor
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor
from opentelemetry.instrumentation.aiohttp_client import AioHttpClientInstrumentor
from opentelemetry.instrumentation.psycopg2 import Psycopg2Instrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.instrumentation.redis import RedisInstrumentor
from opentelemetry.trace.status import Status, StatusCode
from opentelemetry.propagators.b3 import B3MultiFormat
from opentelemetry.propagators.jaeger import JaegerPropagator

logger = logging.getLogger(__name__)


class TracingConfig:
    """Configuration for OpenTelemetry tracing"""
    
    def __init__(
        self,
        service_name: str = "hodos-marketing",
        service_version: str = "1.0.0",
        environment: str = "development",
        jaeger_endpoint: Optional[str] = None,
        otlp_endpoint: Optional[str] = None,
        sampling_rate: float = 0.01,  # 1% for production
        enable_console_export: bool = False,
        enable_logging_instrumentation: bool = True,
        batch_export_timeout: int = 30000,  # 30 seconds
        max_export_batch_size: int = 512,
        export_timeout: int = 30000,
        schedule_delay: int = 5000,  # 5 seconds
        max_queue_size: int = 2048,
    ):
        self.service_name = service_name
        self.service_version = service_version
        self.environment = environment
        self.jaeger_endpoint = jaeger_endpoint or os.getenv("JAEGER_ENDPOINT", "http://localhost:14268/api/traces")
        self.otlp_endpoint = otlp_endpoint or os.getenv("OTLP_ENDPOINT")
        self.sampling_rate = sampling_rate
        self.enable_console_export = enable_console_export
        self.enable_logging_instrumentation = enable_logging_instrumentation
        self.batch_export_timeout = batch_export_timeout
        self.max_export_batch_size = max_export_batch_size
        self.export_timeout = export_timeout
        self.schedule_delay = schedule_delay
        self.max_queue_size = max_queue_size


class CircuitBreaker:
    """Circuit breaker for trace export failures"""
    
    def __init__(self, failure_threshold: int = 5, timeout: float = 60.0):
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.failure_count = 0
        self.last_failure_time = 0
        self.state = "closed"  # closed, open, half_open
    
    def call(self, func, *args, **kwargs):
        """Execute function with circuit breaker logic"""
        if self.state == "open":
            if self._should_attempt_reset():
                self.state = "half_open"
            else:
                raise Exception("Circuit breaker is open")
        
        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure()
            raise e
    
    def _should_attempt_reset(self) -> bool:
        """Check if we should attempt to reset the circuit breaker"""
        import time
        return time.time() - self.last_failure_time >= self.timeout
    
    def _on_success(self):
        """Handle successful operation"""
        self.failure_count = 0
        self.state = "closed"
    
    def _on_failure(self):
        """Handle failed operation"""
        import time
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.failure_threshold:
            self.state = "open"


class HodosBatchSpanProcessor(BatchSpanProcessor):
    """Custom batch span processor with circuit breaker and error handling"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.circuit_breaker = CircuitBreaker()
        self.export_errors = 0
        self.total_exports = 0
    
    def export(self, spans):
        """Export spans with circuit breaker protection"""
        try:
            self.total_exports += 1
            result = self.circuit_breaker.call(super().export, spans)
            logger.debug(f"Successfully exported {len(spans)} spans")
            return result
        except Exception as e:
            self.export_errors += 1
            logger.warning(f"Failed to export spans: {e}")
            # Don't raise exception to prevent blocking the application
            return None
    
    def get_health_metrics(self) -> Dict[str, Any]:
        """Get health metrics for monitoring"""
        return {
            "total_exports": self.total_exports,
            "export_errors": self.export_errors,
            "error_rate": self.export_errors / max(self.total_exports, 1),
            "circuit_breaker_state": self.circuit_breaker.state
        }


class TracingManager:
    """Central manager for OpenTelemetry tracing"""
    
    def __init__(self, config: TracingConfig):
        self.config = config
        self.tracer_provider = None
        self.tracer = None
        self.processors: List[HodosBatchSpanProcessor] = []
        self._initialized = False
    
    def initialize(self):
        """Initialize OpenTelemetry tracing"""
        if self._initialized:
            logger.warning("Tracing already initialized")
            return
        
        try:
            # Create resource with service metadata
            resource = Resource.create({
                ResourceAttributes.SERVICE_NAME: self.config.service_name,
                ResourceAttributes.SERVICE_VERSION: self.config.service_version,
                ResourceAttributes.DEPLOYMENT_ENVIRONMENT: self.config.environment,
                "service.instance.id": os.getenv("HOSTNAME", "unknown"),
            })
            
            # Configure sampling
            sampler = self._create_sampler()
            
            # Create tracer provider
            self.tracer_provider = TracerProvider(
                resource=resource,
                sampler=sampler
            )
            
            # Add span processors
            self._add_span_processors()
            
            # Set global tracer provider
            trace.set_tracer_provider(self.tracer_provider)
            
            # Configure propagators
            self._configure_propagators()
            
            # Initialize instrumentations
            self._initialize_instrumentations()
            
            # Get tracer
            self.tracer = trace.get_tracer(__name__)
            
            self._initialized = True
            logger.info(f"OpenTelemetry tracing initialized for {self.config.service_name}")
            
        except Exception as e:
            logger.error(f"Failed to initialize tracing: {e}")
            raise
    
    def _create_sampler(self):
        """Create appropriate sampler based on configuration"""
        if self.config.environment == "test":
            return AlwaysOff()
        elif self.config.environment == "development" and self.config.sampling_rate == 1.0:
            return AlwaysOn()
        else:
            return TraceIdRatioBased(self.config.sampling_rate)
    
    def _add_span_processors(self):
        """Add span processors for different exporters"""
        
        # Jaeger exporter
        if self.config.jaeger_endpoint:
            try:
                jaeger_exporter = JaegerExporter(
                    endpoint=self.config.jaeger_endpoint,
                )
                
                jaeger_processor = HodosBatchSpanProcessor(
                    jaeger_exporter,
                    max_export_batch_size=self.config.max_export_batch_size,
                    schedule_delay_millis=self.config.schedule_delay,
                    export_timeout_millis=self.config.export_timeout,
                    max_queue_size=self.config.max_queue_size,
                )
                
                self.tracer_provider.add_span_processor(jaeger_processor)
                self.processors.append(jaeger_processor)
                logger.info(f"Added Jaeger exporter: {self.config.jaeger_endpoint}")
                
            except Exception as e:
                logger.error(f"Failed to initialize Jaeger exporter: {e}")
        
        # OTLP exporter
        if self.config.otlp_endpoint:
            try:
                otlp_exporter = OTLPSpanExporter(
                    endpoint=self.config.otlp_endpoint,
                    timeout=self.config.export_timeout // 1000,
                )
                
                otlp_processor = HodosBatchSpanProcessor(
                    otlp_exporter,
                    max_export_batch_size=self.config.max_export_batch_size,
                    schedule_delay_millis=self.config.schedule_delay,
                    export_timeout_millis=self.config.export_timeout,
                    max_queue_size=self.config.max_queue_size,
                )
                
                self.tracer_provider.add_span_processor(otlp_processor)
                self.processors.append(otlp_processor)
                logger.info(f"Added OTLP exporter: {self.config.otlp_endpoint}")
                
            except Exception as e:
                logger.error(f"Failed to initialize OTLP exporter: {e}")
        
        # Console exporter for development
        if self.config.enable_console_export:
            console_exporter = ConsoleSpanExporter()
            console_processor = BatchSpanProcessor(console_exporter)
            self.tracer_provider.add_span_processor(console_processor)
            logger.info("Added console exporter")
    
    def _configure_propagators(self):
        """Configure trace context propagation"""
        propagate.set_global_textmap({
            "b3": B3MultiFormat(),
            "jaeger": JaegerPropagator(),
            "tracecontext": trace.get_current(),
        })
    
    def _initialize_instrumentations(self):
        """Initialize automatic instrumentations"""
        try:
            # HTTP clients
            HTTPXClientInstrumentor().instrument()
            RequestsInstrumentor().instrument()
            AioHttpClientInstrumentor().instrument()
            
            # Database
            Psycopg2Instrumentor().instrument()
            SQLAlchemyInstrumentor().instrument()
            
            # Redis
            RedisInstrumentor().instrument()
            
            # Logging
            if self.config.enable_logging_instrumentation:
                LoggingInstrumentor().instrument(set_logging_format=True)
            
            logger.info("Initialized automatic instrumentations")
            
        except Exception as e:
            logger.error(f"Failed to initialize instrumentations: {e}")
    
    def get_tracer(self, name: str = None) -> trace.Tracer:
        """Get a tracer instance"""
        if not self._initialized:
            raise RuntimeError("Tracing not initialized. Call initialize() first.")
        
        return trace.get_tracer(name or __name__)
    
    def shutdown(self):
        """Shutdown tracing and export remaining spans"""
        if not self._initialized:
            return
        
        try:
            logger.info("Shutting down tracing...")
            
            # Force flush all processors
            for processor in self.processors:
                processor.force_flush(timeout_millis=10000)
            
            # Shutdown tracer provider
            if self.tracer_provider:
                self.tracer_provider.shutdown()
            
            logger.info("Tracing shutdown complete")
            
        except Exception as e:
            logger.error(f"Error during tracing shutdown: {e}")
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get health status of tracing system"""
        if not self._initialized:
            return {"status": "not_initialized"}
        
        health = {
            "status": "healthy",
            "initialized": self._initialized,
            "config": {
                "service_name": self.config.service_name,
                "environment": self.config.environment,
                "sampling_rate": self.config.sampling_rate,
            },
            "processors": [p.get_health_metrics() for p in self.processors]
        }
        
        # Check if any processors have high error rates
        for processor_metrics in health["processors"]:
            if processor_metrics["error_rate"] > 0.1:  # More than 10% errors
                health["status"] = "degraded"
                break
        
        return health


# Global tracing manager instance
_tracing_manager: Optional[TracingManager] = None


def initialize_tracing(config: TracingConfig) -> TracingManager:
    """Initialize global tracing manager"""
    global _tracing_manager
    
    if _tracing_manager is not None:
        logger.warning("Tracing already initialized")
        return _tracing_manager
    
    _tracing_manager = TracingManager(config)
    _tracing_manager.initialize()
    return _tracing_manager


def get_tracer(name: str = None) -> trace.Tracer:
    """Get a tracer instance"""
    if _tracing_manager is None:
        raise RuntimeError("Tracing not initialized. Call initialize_tracing() first.")
    
    return _tracing_manager.get_tracer(name)


def shutdown_tracing():
    """Shutdown global tracing"""
    global _tracing_manager
    
    if _tracing_manager:
        _tracing_manager.shutdown()
        _tracing_manager = None


def get_tracing_health() -> Dict[str, Any]:
    """Get health status of tracing system"""
    if _tracing_manager is None:
        return {"status": "not_initialized"}
    
    return _tracing_manager.get_health_status()


def trace_function(
    name: Optional[str] = None,
    attributes: Optional[Dict[str, Any]] = None,
    record_exception: bool = True
):
    """Decorator to trace function execution"""
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            span_name = name or f"{func.__module__}.{func.__qualname__}"
            tracer = get_tracer()
            
            with tracer.start_as_current_span(span_name) as span:
                if attributes:
                    for key, value in attributes.items():
                        span.set_attribute(key, value)
                
                try:
                    if asyncio.iscoroutinefunction(func):
                        result = await func(*args, **kwargs)
                    else:
                        result = func(*args, **kwargs)
                    
                    span.set_status(Status(StatusCode.OK))
                    return result
                
                except Exception as e:
                    span.set_status(Status(StatusCode.ERROR, str(e)))
                    if record_exception:
                        span.record_exception(e)
                    raise
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            span_name = name or f"{func.__module__}.{func.__qualname__}"
            tracer = get_tracer()
            
            with tracer.start_as_current_span(span_name) as span:
                if attributes:
                    for key, value in attributes.items():
                        span.set_attribute(key, value)
                
                try:
                    result = func(*args, **kwargs)
                    span.set_status(Status(StatusCode.OK))
                    return result
                
                except Exception as e:
                    span.set_status(Status(StatusCode.ERROR, str(e)))
                    if record_exception:
                        span.record_exception(e)
                    raise
        
        # Return appropriate wrapper based on function type
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


@asynccontextmanager
async def trace_span(
    name: str,
    attributes: Optional[Dict[str, Any]] = None,
    tracer_name: Optional[str] = None
):
    """Context manager for creating traced spans"""
    tracer = get_tracer(tracer_name)
    
    with tracer.start_as_current_span(name) as span:
        if attributes:
            for key, value in attributes.items():
                span.set_attribute(key, value)
        
        try:
            yield span
            span.set_status(Status(StatusCode.OK))
        except Exception as e:
            span.set_status(Status(StatusCode.ERROR, str(e)))
            span.record_exception(e)
            raise


def set_span_attributes(span: trace.Span, attributes: Dict[str, Any]):
    """Helper to set multiple span attributes"""
    for key, value in attributes.items():
        # Convert values to strings if needed
        if value is not None:
            span.set_attribute(key, str(value))


def add_business_context(
    span: trace.Span,
    user_id: Optional[str] = None,
    campaign_id: Optional[str] = None,
    platform: Optional[str] = None,
    organization_id: Optional[str] = None
):
    """Add business context to span"""
    if user_id:
        span.set_attribute("user.id", user_id)
    if campaign_id:
        span.set_attribute("campaign.id", campaign_id)
    if platform:
        span.set_attribute("platform", platform)
    if organization_id:
        span.set_attribute("organization.id", organization_id)