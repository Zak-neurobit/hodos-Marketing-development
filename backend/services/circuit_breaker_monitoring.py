"""Circuit Breaker Monitoring and Metrics Integration.

Comprehensive monitoring, metrics collection, and alerting for circuit breakers
with integration into existing monitoring infrastructure.
"""

import asyncio
import time
from datetime import datetime, UTC, timedelta
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import json

try:
    from prometheus_client import Counter, Gauge, Histogram, Summary, Info
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False

from core.circuit_breaker import (
    CircuitBreaker,
    CircuitBreakerState,
    circuit_breaker_manager,
)
from core.circuit_config import circuit_config_manager
from services.platform_circuit_breakers import platform_circuit_breaker_manager
from services.external_apis import external_api_manager
from services.circuit_breaker_fallbacks import fallback_orchestrator, FallbackStrategy
from core.monitoring import logger, log_alert, get_system_metrics
from core.config import settings


class CircuitBreakerMetricType(Enum):
    """Types of circuit breaker metrics."""
    STATE_CHANGES = "state_changes"
    REQUEST_COUNT = "request_count"
    FAILURE_COUNT = "failure_count"
    SUCCESS_COUNT = "success_count"
    RESPONSE_TIME = "response_time"
    FALLBACK_COUNT = "fallback_count"
    RECOVERY_TIME = "recovery_time"
    HEALTH_CHECK = "health_check"


@dataclass
class CircuitBreakerMetrics:
    """Circuit breaker metrics snapshot."""
    circuit_breaker_name: str
    state: str
    total_requests: int
    successful_requests: int
    failed_requests: int
    success_rate: float
    average_response_time: float
    consecutive_failures: int
    consecutive_successes: int
    state_changes: int
    last_state_change: Optional[float]
    last_failure_time: Optional[float]
    last_success_time: Optional[float]
    health_check_failures: int
    timestamp: str


class CircuitBreakerPrometheusMetrics:
    """Prometheus metrics for circuit breakers."""
    
    def __init__(self):
        if not PROMETHEUS_AVAILABLE:
            logger.warning("Prometheus not available, metrics will be limited")
            return
        
        # Circuit breaker state metrics
        self.circuit_breaker_state = Gauge(
            'circuit_breaker_state',
            'Circuit breaker current state (0=CLOSED, 1=HALF_OPEN, 2=OPEN)',
            ['circuit_breaker', 'service_type']
        )
        
        # Request metrics
        self.circuit_breaker_requests_total = Counter(
            'circuit_breaker_requests_total',
            'Total requests through circuit breakers',
            ['circuit_breaker', 'service_type', 'status']
        )
        
        self.circuit_breaker_failures_total = Counter(
            'circuit_breaker_failures_total',
            'Total failures in circuit breakers',
            ['circuit_breaker', 'service_type', 'failure_type']
        )
        
        # Response time metrics
        self.circuit_breaker_response_time = Histogram(
            'circuit_breaker_response_time_seconds',
            'Circuit breaker response time',
            ['circuit_breaker', 'service_type'],
            buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, float('inf'))
        )
        
        # State change metrics
        self.circuit_breaker_state_changes_total = Counter(
            'circuit_breaker_state_changes_total',
            'Total circuit breaker state changes',
            ['circuit_breaker', 'service_type', 'from_state', 'to_state']
        )
        
        # Success rate gauge
        self.circuit_breaker_success_rate = Gauge(
            'circuit_breaker_success_rate',
            'Circuit breaker success rate (0-1)',
            ['circuit_breaker', 'service_type']
        )
        
        # Health check metrics
        self.circuit_breaker_health_checks_total = Counter(
            'circuit_breaker_health_checks_total',
            'Total circuit breaker health checks',
            ['circuit_breaker', 'service_type', 'status']
        )
        
        # Recovery time metrics
        self.circuit_breaker_recovery_time = Histogram(
            'circuit_breaker_recovery_time_seconds',
            'Time taken for circuit breaker to recover',
            ['circuit_breaker', 'service_type'],
            buckets=(1, 5, 10, 30, 60, 300, 600, 1800, 3600, float('inf'))
        )
        
        # Fallback metrics
        self.circuit_breaker_fallbacks_total = Counter(
            'circuit_breaker_fallbacks_total',
            'Total circuit breaker fallback executions',
            ['circuit_breaker', 'service_type', 'fallback_strategy', 'status']
        )
        
        # Configuration info
        self.circuit_breaker_info = Info(
            'circuit_breaker_info',
            'Circuit breaker configuration information',
            ['circuit_breaker', 'service_type']
        )
        
        logger.info("Initialized Prometheus metrics for circuit breakers")
    
    def record_request(self, circuit_breaker_name: str, service_type: str, success: bool, response_time: float):
        """Record a circuit breaker request."""
        if not PROMETHEUS_AVAILABLE:
            return
        
        status = "success" if success else "failure"
        
        self.circuit_breaker_requests_total.labels(
            circuit_breaker=circuit_breaker_name,
            service_type=service_type,
            status=status
        ).inc()
        
        self.circuit_breaker_response_time.labels(
            circuit_breaker=circuit_breaker_name,
            service_type=service_type
        ).observe(response_time)
    
    def record_state_change(
        self, 
        circuit_breaker_name: str, 
        service_type: str, 
        from_state: CircuitBreakerState, 
        to_state: CircuitBreakerState
    ):
        """Record a circuit breaker state change."""
        if not PROMETHEUS_AVAILABLE:
            return
        
        self.circuit_breaker_state_changes_total.labels(
            circuit_breaker=circuit_breaker_name,
            service_type=service_type,
            from_state=from_state.value,
            to_state=to_state.value
        ).inc()
        
        # Update current state
        state_value = {"closed": 0, "half_open": 1, "open": 2}.get(to_state.value, 0)
        self.circuit_breaker_state.labels(
            circuit_breaker=circuit_breaker_name,
            service_type=service_type
        ).set(state_value)
    
    def record_failure(self, circuit_breaker_name: str, service_type: str, failure_type: str):
        """Record a circuit breaker failure."""
        if not PROMETHEUS_AVAILABLE:
            return
        
        self.circuit_breaker_failures_total.labels(
            circuit_breaker=circuit_breaker_name,
            service_type=service_type,
            failure_type=failure_type
        ).inc()
    
    def record_health_check(self, circuit_breaker_name: str, service_type: str, success: bool):
        """Record a health check result."""
        if not PROMETHEUS_AVAILABLE:
            return
        
        status = "success" if success else "failure"
        self.circuit_breaker_health_checks_total.labels(
            circuit_breaker=circuit_breaker_name,
            service_type=service_type,
            status=status
        ).inc()
    
    def record_fallback(
        self, 
        circuit_breaker_name: str, 
        service_type: str, 
        fallback_strategy: FallbackStrategy, 
        success: bool
    ):
        """Record a fallback execution."""
        if not PROMETHEUS_AVAILABLE:
            return
        
        status = "success" if success else "failure"
        self.circuit_breaker_fallbacks_total.labels(
            circuit_breaker=circuit_breaker_name,
            service_type=service_type,
            fallback_strategy=fallback_strategy.value,
            status=status
        ).inc()
    
    def update_success_rate(self, circuit_breaker_name: str, service_type: str, success_rate: float):
        """Update success rate gauge."""
        if not PROMETHEUS_AVAILABLE:
            return
        
        self.circuit_breaker_success_rate.labels(
            circuit_breaker=circuit_breaker_name,
            service_type=service_type
        ).set(success_rate)
    
    def record_recovery_time(self, circuit_breaker_name: str, service_type: str, recovery_time: float):
        """Record circuit breaker recovery time."""
        if not PROMETHEUS_AVAILABLE:
            return
        
        self.circuit_breaker_recovery_time.labels(
            circuit_breaker=circuit_breaker_name,
            service_type=service_type
        ).observe(recovery_time)
    
    def update_configuration_info(self, circuit_breaker_name: str, service_type: str, config: Dict[str, Any]):
        """Update circuit breaker configuration information."""
        if not PROMETHEUS_AVAILABLE:
            return
        
        self.circuit_breaker_info.labels(
            circuit_breaker=circuit_breaker_name,
            service_type=service_type
        ).info(config)


class CircuitBreakerMonitor:
    """Comprehensive circuit breaker monitoring system."""
    
    def __init__(self):
        self.prometheus_metrics = CircuitBreakerPrometheusMetrics()
        self.monitoring_interval = 30  # seconds
        self.alert_thresholds = {
            "high_failure_rate": 0.5,  # 50% failure rate
            "consecutive_failures": 5,
            "circuit_open_duration": 300,  # 5 minutes
            "recovery_time_high": 600,  # 10 minutes
        }
        
        # State tracking for alerts
        self.last_states = {}
        self.state_change_times = {}
        self.monitoring_task: Optional[asyncio.Task] = None
        
        logger.info("Initialized circuit breaker monitor")
    
    async def start_monitoring(self):
        """Start continuous monitoring of circuit breakers."""
        if self.monitoring_task and not self.monitoring_task.done():
            logger.warning("Circuit breaker monitoring already running")
            return
        
        self.monitoring_task = asyncio.create_task(self._monitoring_loop())
        logger.info("Started circuit breaker monitoring")
    
    async def stop_monitoring(self):
        """Stop continuous monitoring."""
        if self.monitoring_task and not self.monitoring_task.done():
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        
        logger.info("Stopped circuit breaker monitoring")
    
    async def _monitoring_loop(self):
        """Main monitoring loop."""
        while True:
            try:
                await self._collect_metrics()
                await self._check_alerts()
                await asyncio.sleep(self.monitoring_interval)
            
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in circuit breaker monitoring loop: {e}")
                await asyncio.sleep(self.monitoring_interval)
    
    async def _collect_metrics(self):
        """Collect metrics from all circuit breakers."""
        try:
            # Collect from circuit breaker manager
            cb_stats = circuit_breaker_manager.get_all_stats()
            
            # Collect from platform circuit breakers
            platform_stats = platform_circuit_breaker_manager.get_all_stats()
            
            # Collect from external API manager
            api_stats = external_api_manager.get_all_stats()
            
            # Process all statistics
            all_stats = {
                **cb_stats,
                **platform_stats,
                **api_stats.get('http_clients', {}),
                **api_stats.get('database_connections', {}),
                **api_stats.get('redis_connections', {}),
                **api_stats.get('webhook_clients', {}),
            }
            
            for cb_name, stats in all_stats.items():
                await self._process_circuit_breaker_stats(cb_name, stats)
            
        except Exception as e:
            logger.error(f"Failed to collect circuit breaker metrics: {e}")
    
    async def _process_circuit_breaker_stats(self, cb_name: str, stats: Dict[str, Any]):
        """Process individual circuit breaker statistics."""
        try:
            service_type = stats.get('service_type', 'unknown')
            current_state = stats.get('state', 'closed')
            
            # Track state changes
            previous_state = self.last_states.get(cb_name)
            if previous_state and previous_state != current_state:
                self._record_state_change(cb_name, service_type, previous_state, current_state)
            
            self.last_states[cb_name] = current_state
            
            # Update Prometheus metrics
            self.prometheus_metrics.update_success_rate(
                cb_name, service_type, stats.get('success_rate', 0)
            )
            
            # Record configuration info
            config_info = {
                'failure_threshold': str(stats.get('config', {}).get('failure_threshold', 'unknown')),
                'recovery_timeout': str(stats.get('config', {}).get('recovery_timeout', 'unknown')),
                'timeout': str(stats.get('config', {}).get('timeout', 'unknown')),
            }
            self.prometheus_metrics.update_configuration_info(cb_name, service_type, config_info)
            
        except Exception as e:
            logger.error(f"Failed to process stats for {cb_name}: {e}")
    
    def _record_state_change(self, cb_name: str, service_type: str, from_state: str, to_state: str):
        """Record state change and calculate recovery time if applicable."""
        current_time = time.time()
        
        # Record the state change
        from_state_enum = CircuitBreakerState(from_state)
        to_state_enum = CircuitBreakerState(to_state)
        
        self.prometheus_metrics.record_state_change(
            cb_name, service_type, from_state_enum, to_state_enum
        )
        
        # Track state change timing
        if to_state == 'open':
            self.state_change_times[cb_name] = current_time
        elif to_state == 'closed' and from_state in ['open', 'half_open']:
            # Calculate recovery time
            open_time = self.state_change_times.get(cb_name)
            if open_time:
                recovery_time = current_time - open_time
                self.prometheus_metrics.record_recovery_time(cb_name, service_type, recovery_time)
                
                logger.info(
                    f"Circuit breaker {cb_name} recovered",
                    extra={
                        "circuit_breaker": cb_name,
                        "recovery_time": recovery_time,
                        "service_type": service_type
                    }
                )
        
        logger.info(
            f"Circuit breaker state changed: {cb_name}",
            extra={
                "circuit_breaker": cb_name,
                "from_state": from_state,
                "to_state": to_state,
                "service_type": service_type
            }
        )
    
    async def _check_alerts(self):
        """Check for alert conditions."""
        try:
            # Get current stats
            all_stats = {
                **circuit_breaker_manager.get_all_stats(),
                **platform_circuit_breaker_manager.get_all_stats(),
            }
            
            current_time = time.time()
            
            for cb_name, stats in all_stats.items():
                await self._check_circuit_breaker_alerts(cb_name, stats, current_time)
            
        except Exception as e:
            logger.error(f"Failed to check circuit breaker alerts: {e}")
    
    async def _check_circuit_breaker_alerts(self, cb_name: str, stats: Dict[str, Any], current_time: float):
        """Check alerts for individual circuit breaker."""
        try:
            service_type = stats.get('service_type', 'unknown')
            state = stats.get('state', 'closed')
            success_rate = stats.get('success_rate', 1.0)
            consecutive_failures = stats.get('consecutive_failures', 0)
            
            # High failure rate alert
            if success_rate < self.alert_thresholds["high_failure_rate"]:
                log_alert(
                    alert_type="circuit_breaker_high_failure_rate",
                    message=f"Circuit breaker {cb_name} has high failure rate: {success_rate:.2%}",
                    severity="warning",
                    metadata={
                        "circuit_breaker": cb_name,
                        "service_type": service_type,
                        "success_rate": success_rate,
                        "threshold": self.alert_thresholds["high_failure_rate"],
                    }
                )
            
            # Consecutive failures alert
            if consecutive_failures >= self.alert_thresholds["consecutive_failures"]:
                log_alert(
                    alert_type="circuit_breaker_consecutive_failures",
                    message=f"Circuit breaker {cb_name} has {consecutive_failures} consecutive failures",
                    severity="warning",
                    metadata={
                        "circuit_breaker": cb_name,
                        "service_type": service_type,
                        "consecutive_failures": consecutive_failures,
                        "threshold": self.alert_thresholds["consecutive_failures"],
                    }
                )
            
            # Circuit open duration alert
            if state == 'open':
                open_time = self.state_change_times.get(cb_name)
                if open_time and (current_time - open_time) > self.alert_thresholds["circuit_open_duration"]:
                    duration = current_time - open_time
                    log_alert(
                        alert_type="circuit_breaker_long_open",
                        message=f"Circuit breaker {cb_name} has been open for {duration:.0f} seconds",
                        severity="critical",
                        metadata={
                            "circuit_breaker": cb_name,
                            "service_type": service_type,
                            "open_duration": duration,
                            "threshold": self.alert_thresholds["circuit_open_duration"],
                        }
                    )
            
        except Exception as e:
            logger.error(f"Failed to check alerts for {cb_name}: {e}")
    
    def record_request_metrics(
        self, 
        circuit_breaker_name: str, 
        service_type: str, 
        success: bool, 
        response_time: float,
        failure_type: Optional[str] = None
    ):
        """Record request metrics."""
        self.prometheus_metrics.record_request(circuit_breaker_name, service_type, success, response_time)
        
        if not success and failure_type:
            self.prometheus_metrics.record_failure(circuit_breaker_name, service_type, failure_type)
    
    def record_health_check_result(self, circuit_breaker_name: str, service_type: str, success: bool):
        """Record health check result."""
        self.prometheus_metrics.record_health_check(circuit_breaker_name, service_type, success)
    
    def record_fallback_execution(
        self, 
        circuit_breaker_name: str, 
        service_type: str, 
        fallback_strategy: FallbackStrategy, 
        success: bool
    ):
        """Record fallback strategy execution."""
        self.prometheus_metrics.record_fallback(circuit_breaker_name, service_type, fallback_strategy, success)
    
    async def get_monitoring_dashboard_data(self) -> Dict[str, Any]:
        """Get comprehensive monitoring data for dashboard."""
        try:
            # Collect all statistics
            cb_stats = circuit_breaker_manager.get_all_stats()
            platform_stats = platform_circuit_breaker_manager.get_all_stats()
            api_stats = external_api_manager.get_all_stats()
            config_data = circuit_config_manager.get_dashboard_data()
            fallback_stats = fallback_orchestrator.get_fallback_stats()
            system_metrics = get_system_metrics()
            
            # Calculate aggregate metrics
            total_circuit_breakers = len(cb_stats) + len(platform_stats)
            open_circuit_breakers = sum(
                1 for stats in {**cb_stats, **platform_stats}.values()
                if stats.get('state') == 'open'
            )
            
            # Calculate overall success rate
            total_requests = sum(stats.get('total_requests', 0) for stats in {**cb_stats, **platform_stats}.values())
            successful_requests = sum(stats.get('successful_requests', 0) for stats in {**cb_stats, **platform_stats}.values())
            overall_success_rate = successful_requests / total_requests if total_requests > 0 else 1.0
            
            # Group circuit breakers by state
            circuit_breakers_by_state = {"closed": [], "half_open": [], "open": []}
            for name, stats in {**cb_stats, **platform_stats}.items():
                state = stats.get('state', 'closed')
                circuit_breakers_by_state[state].append({
                    "name": name,
                    "service_type": stats.get('service_type', 'unknown'),
                    "success_rate": stats.get('success_rate', 0),
                    "total_requests": stats.get('total_requests', 0),
                    "consecutive_failures": stats.get('consecutive_failures', 0),
                    "last_failure_time": stats.get('last_failure_time'),
                })
            
            # Recent alerts (this would come from your alerting system)
            recent_alerts = await self._get_recent_alerts()
            
            dashboard_data = {
                "overview": {
                    "total_circuit_breakers": total_circuit_breakers,
                    "open_circuit_breakers": open_circuit_breakers,
                    "degraded_circuit_breakers": len(circuit_breakers_by_state["half_open"]),
                    "healthy_circuit_breakers": len(circuit_breakers_by_state["closed"]),
                    "overall_success_rate": overall_success_rate,
                    "total_requests": total_requests,
                    "successful_requests": successful_requests,
                },
                "circuit_breakers_by_state": circuit_breakers_by_state,
                "platform_health": await platform_circuit_breaker_manager.health_check(),
                "api_connections_health": await external_api_manager.health_check(),
                "system_metrics": system_metrics,
                "configuration": config_data,
                "fallback_strategies": fallback_stats,
                "recent_alerts": recent_alerts,
                "monitoring": {
                    "monitoring_interval": self.monitoring_interval,
                    "alert_thresholds": self.alert_thresholds,
                    "last_collection": datetime.now(UTC).isoformat(),
                },
                "timestamp": datetime.now(UTC).isoformat(),
            }
            
            return dashboard_data
            
        except Exception as e:
            logger.error(f"Failed to generate monitoring dashboard data: {e}")
            return {
                "error": str(e),
                "timestamp": datetime.now(UTC).isoformat(),
            }
    
    async def _get_recent_alerts(self) -> List[Dict[str, Any]]:
        """Get recent circuit breaker alerts."""
        # This is a placeholder - in a real implementation, you would
        # query your alerting system or database for recent alerts
        return [
            {
                "id": "alert_1",
                "type": "circuit_breaker_open",
                "circuit_breaker": "google_ads_api",
                "severity": "warning",
                "message": "Google Ads API circuit breaker is open",
                "timestamp": (datetime.now(UTC) - timedelta(minutes=5)).isoformat(),
                "acknowledged": False,
            },
            {
                "id": "alert_2", 
                "type": "high_failure_rate",
                "circuit_breaker": "facebook_marketing_api",
                "severity": "warning",
                "message": "Facebook Marketing API has high failure rate: 60%",
                "timestamp": (datetime.now(UTC) - timedelta(minutes=15)).isoformat(),
                "acknowledged": True,
            },
        ]
    
    async def get_circuit_breaker_history(
        self, 
        circuit_breaker_name: str, 
        hours: int = 24
    ) -> Dict[str, Any]:
        """Get historical data for a specific circuit breaker."""
        # This would typically query a time series database
        # For now, return current stats with placeholder historical data
        try:
            current_stats = circuit_breaker_manager._circuit_breakers.get(circuit_breaker_name)
            if not current_stats:
                current_stats = platform_circuit_breaker_manager.get_all_stats().get(circuit_breaker_name)
            
            if not current_stats:
                return {"error": f"Circuit breaker {circuit_breaker_name} not found"}
            
            # Generate placeholder time series data
            now = datetime.now(UTC)
            time_points = [(now - timedelta(hours=i)).isoformat() for i in range(hours, 0, -1)]
            
            history = {
                "circuit_breaker": circuit_breaker_name,
                "time_range_hours": hours,
                "current_stats": current_stats.get_stats() if hasattr(current_stats, 'get_stats') else current_stats,
                "time_series": {
                    "timestamps": time_points,
                    "success_rate": [0.95 + (i % 10) * 0.005 for i in range(hours)],  # Simulated data
                    "request_count": [100 + (i % 20) * 5 for i in range(hours)],
                    "response_time": [0.5 + (i % 15) * 0.1 for i in range(hours)],
                    "state": ["closed"] * hours,  # Simplified
                },
                "events": [
                    {
                        "timestamp": (now - timedelta(hours=2)).isoformat(),
                        "type": "state_change",
                        "from_state": "closed",
                        "to_state": "half_open",
                        "reason": "Health check passed",
                    },
                    {
                        "timestamp": (now - timedelta(hours=3)).isoformat(),
                        "type": "state_change", 
                        "from_state": "open",
                        "to_state": "closed",
                        "reason": "Recovery completed",
                    },
                ],
                "generated_at": now.isoformat(),
            }
            
            return history
            
        except Exception as e:
            logger.error(f"Failed to get circuit breaker history for {circuit_breaker_name}: {e}")
            return {
                "error": str(e),
                "circuit_breaker": circuit_breaker_name,
            }


# Global monitoring instance
circuit_breaker_monitor = CircuitBreakerMonitor()


# Convenience functions for recording metrics
def record_circuit_breaker_request(
    circuit_breaker_name: str,
    service_type: str,
    success: bool,
    response_time: float,
    failure_type: Optional[str] = None
):
    """Record circuit breaker request metrics."""
    circuit_breaker_monitor.record_request_metrics(
        circuit_breaker_name, service_type, success, response_time, failure_type
    )


def record_circuit_breaker_health_check(circuit_breaker_name: str, service_type: str, success: bool):
    """Record circuit breaker health check result."""
    circuit_breaker_monitor.record_health_check_result(circuit_breaker_name, service_type, success)


def record_circuit_breaker_fallback(
    circuit_breaker_name: str,
    service_type: str, 
    fallback_strategy: FallbackStrategy,
    success: bool
):
    """Record circuit breaker fallback execution."""
    circuit_breaker_monitor.record_fallback_execution(
        circuit_breaker_name, service_type, fallback_strategy, success
    )


async def start_circuit_breaker_monitoring():
    """Start circuit breaker monitoring."""
    await circuit_breaker_monitor.start_monitoring()


async def stop_circuit_breaker_monitoring():
    """Stop circuit breaker monitoring."""
    await circuit_breaker_monitor.stop_monitoring()


async def get_circuit_breaker_dashboard() -> Dict[str, Any]:
    """Get circuit breaker monitoring dashboard data."""
    return await circuit_breaker_monitor.get_monitoring_dashboard_data()


async def get_circuit_breaker_history(circuit_breaker_name: str, hours: int = 24) -> Dict[str, Any]:
    """Get historical data for a circuit breaker."""
    return await circuit_breaker_monitor.get_circuit_breaker_history(circuit_breaker_name, hours)


# Export
__all__ = [
    "CircuitBreakerMetricType",
    "CircuitBreakerMetrics",
    "CircuitBreakerPrometheusMetrics",
    "CircuitBreakerMonitor",
    "circuit_breaker_monitor",
    "record_circuit_breaker_request",
    "record_circuit_breaker_health_check",
    "record_circuit_breaker_fallback",
    "start_circuit_breaker_monitoring",
    "stop_circuit_breaker_monitoring",
    "get_circuit_breaker_dashboard",
    "get_circuit_breaker_history",
]