"""Infrastructure optimization for HODOS production deployment.

This module implements enterprise-grade infrastructure optimizations including:
- Redis high availability configuration with sentinel
- Load balancing strategies for multi-instance deployment
- CDN integration for static asset optimization
- Network latency reduction techniques
- Container resource optimization
- Horizontal scaling automation
"""

import logging
import time
from datetime import datetime
from typing import Any, Optional

import aiohttp
import redis.asyncio as redis
import redis.sentinel
from redis.sentinel import Sentinel

from .config import settings

logger = logging.getLogger(__name__)


class RedisOptimizer:
    """Redis high availability and performance optimization."""

    def __init__(self):
        self.redis_clients: dict[str, redis.Redis] = {}
        self.sentinel: Optional[Sentinel] = None
        self.redis_metrics = {
            "connection_count": 0,
            "operations_per_second": 0,
            "memory_usage": 0,
            "hit_rate": 0.0,
            "latency_ms": 0.0,
        }

    async def initialize_ha_redis(self) -> bool:
        """Initialize Redis with high availability configuration."""
        try:
            # Primary Redis configuration
            if settings.REDIS_URL:
                self.redis_clients["primary"] = redis.from_url(
                    settings.REDIS_URL,
                    decode_responses=True,
                    retry_on_timeout=True,
                    socket_connect_timeout=5,
                    socket_timeout=5,
                    max_connections=100,
                )

                # Test connection
                await self.redis_clients["primary"].ping()
                logger.info("Primary Redis connection established")

            # Sentinel configuration for HA (if configured)
            if (
                hasattr(settings, "REDIS_SENTINEL_HOSTS")
                and settings.REDIS_SENTINEL_HOSTS
            ):
                sentinel_hosts = [
                    (host.split(":")[0], int(host.split(":")[1]))
                    for host in settings.REDIS_SENTINEL_HOSTS.split(",")
                ]

                self.sentinel = Sentinel(
                    sentinel_hosts,
                    socket_timeout=0.1,
                    socket_connect_timeout=0.1,
                )

                # Get master connection
                master = self.sentinel.master_for(
                    getattr(settings, "REDIS_SENTINEL_SERVICE", "hodos-redis"),
                    decode_responses=True,
                )

                self.redis_clients["ha_master"] = master
                logger.info("Redis Sentinel HA configuration established")

            return True

        except Exception as e:
            logger.error(f"Failed to initialize Redis HA: {e}")
            return False

    async def get_optimized_redis_client(
        self,
        operation_type: str = "default",
    ) -> redis.Redis:
        """Get optimized Redis client based on operation type."""
        # Use HA master for writes, can use read replica for reads
        if operation_type == "write" and "ha_master" in self.redis_clients:
            return self.redis_clients["ha_master"]
        elif "primary" in self.redis_clients:
            return self.redis_clients["primary"]
        else:
            raise ConnectionError("No Redis client available")

    async def optimize_redis_configuration(self) -> dict[str, Any]:
        """Apply Redis performance optimizations."""
        optimizations = {"applied": [], "failed": [], "recommendations": []}

        try:
            client = await self.get_optimized_redis_client()

            # Configure memory optimization
            memory_configs = {
                "maxmemory-policy": "allkeys-lru",
                "maxmemory-samples": "10",
                "tcp-keepalive": "60",
                "timeout": "300",
                "databases": "1",
            }

            for config, value in memory_configs.items():
                try:
                    await client.config_set(config, value)
                    optimizations["applied"].append(f"{config}={value}")
                except Exception as e:
                    optimizations["failed"].append(f"{config}: {e}")

            # Performance monitoring setup
            await client.config_set("slowlog-log-slower-than", "10000")
            await client.config_set("slowlog-max-len", "128")

            optimizations["applied"].append("Slow query logging enabled")

        except Exception as e:
            logger.error(f"Redis optimization failed: {e}")
            optimizations["failed"].append(f"General optimization: {e}")

        return optimizations

    async def monitor_redis_performance(self) -> dict[str, Any]:
        """Monitor Redis performance metrics."""
        try:
            client = await self.get_optimized_redis_client()
            info = await client.info()

            self.redis_metrics.update(
                {
                    "connection_count": info.get("connected_clients", 0),
                    "operations_per_second": info.get("instantaneous_ops_per_sec", 0),
                    "memory_usage": info.get("used_memory", 0),
                    "hit_rate": info.get("keyspace_hit_rate", 0.0),
                    "uptime": info.get("uptime_in_seconds", 0),
                },
            )

            # Calculate latency
            start_time = time.time()
            await client.ping()
            latency = (time.time() - start_time) * 1000
            self.redis_metrics["latency_ms"] = latency

            return {
                "timestamp": datetime.utcnow().isoformat(),
                "metrics": self.redis_metrics.copy(),
                "health_score": self._calculate_redis_health_score(),
            }

        except Exception as e:
            logger.error(f"Redis monitoring failed: {e}")
            return {"error": str(e)}

    def _calculate_redis_health_score(self) -> dict[str, Any]:
        """Calculate Redis health score."""
        score = 100
        issues = []

        # Check latency
        if self.redis_metrics["latency_ms"] > 10:
            score -= 20
            issues.append(f"High latency: {self.redis_metrics['latency_ms']:.2f}ms")
        elif self.redis_metrics["latency_ms"] > 5:
            score -= 10
            issues.append("Elevated latency")

        # Check hit rate
        if self.redis_metrics["hit_rate"] < 0.8:
            score -= 15
            issues.append(f"Low hit rate: {self.redis_metrics['hit_rate']:.2%}")

        # Check connections
        if self.redis_metrics["connection_count"] > 80:
            score -= 10
            issues.append("High connection count")

        return {
            "score": max(0, score),
            "status": "healthy"
            if score >= 80
            else "degraded"
            if score >= 60
            else "unhealthy",
            "issues": issues,
        }


class LoadBalancerOptimizer:
    """Load balancing optimization for multi-instance deployment."""

    def __init__(self):
        self.instance_health = {}
        self.traffic_distribution = {}
        self.health_check_interval = 30

    async def configure_load_balancing(self, instances: list[str]) -> Dict[str, Any]:
        """Configure optimal load balancing strategy."""
        config = {
            "strategy": "least_connections",
            "health_check": {
                "interval": self.health_check_interval,
                "timeout": 5,
                "retries": 3,
                "path": "/api/v1/health",
            },
            "sticky_sessions": True,
            "instances": [],
            "weights": {},
        }

        # Configure instance weights based on capacity
        for instance in instances:
            weight = 100  # Default weight

            # Adjust weight based on instance type/size
            if "large" in instance.lower():
                weight = 150
            elif "small" in instance.lower():
                weight = 75

            config["instances"].append(
                {
                    "host": instance,
                    "weight": weight,
                    "max_connections": 500,
                    "backup": False,
                },
            )

            config["weights"][instance] = weight

        return config

    async def monitor_instance_health(self, instances: list[str]) -> Dict[str, Any]:
        """Monitor health of all instances."""
        health_results = {}

        async with aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=5),
        ) as session:
            for instance in instances:
                try:
                    health_url = f"http://{instance}/api/v1/health"
                    start_time = time.time()

                    async with session.get(health_url) as response:
                        response_time = time.time() - start_time

                        health_results[instance] = {
                            "status": "healthy"
                            if response.status == 200
                            else "unhealthy",
                            "response_time": response_time,
                            "status_code": response.status,
                            "timestamp": datetime.utcnow().isoformat(),
                        }

                except Exception as e:
                    health_results[instance] = {
                        "status": "unhealthy",
                        "error": str(e),
                        "timestamp": datetime.utcnow().isoformat(),
                    }

        # Update instance health tracking
        self.instance_health.update(health_results)

        return {
            "timestamp": datetime.utcnow().isoformat(),
            "instances": health_results,
            "summary": self._calculate_cluster_health(health_results),
        }

    def _calculate_cluster_health(
        self, health_results: dict[str, Any]
    ) -> Dict[str, Any]:
        """Calculate overall cluster health."""
        total_instances = len(health_results)
        healthy_instances = sum(
            1 for result in health_results.values() if result.get("status") == "healthy"
        )

        health_percentage = (
            (healthy_instances / total_instances) * 100 if total_instances > 0 else 0
        )

        return {
            "total_instances": total_instances,
            "healthy_instances": healthy_instances,
            "health_percentage": health_percentage,
            "status": "healthy"
            if health_percentage >= 80
            else "degraded"
            if health_percentage >= 60
            else "critical",
        }


class CDNOptimizer:
    """CDN integration and optimization for static assets."""

    def __init__(self):
        self.cdn_config = {
            "enabled": False,
            "provider": None,
            "domains": [],
            "cache_rules": [],
        }

    def configure_cdn_optimization(self) -> dict[str, Any]:
        """Configure CDN optimization strategies."""
        return {
            "cache_rules": [
                {
                    "path_pattern": "/static/*",
                    "cache_duration": "1y",
                    "description": "Static assets (CSS, JS, images)",
                },
                {
                    "path_pattern": "/api/v1/documents/*/thumbnail",
                    "cache_duration": "1d",
                    "description": "Document thumbnails",
                },
                {
                    "path_pattern": "/api/v1/templates/*",
                    "cache_duration": "4h",
                    "description": "Legal document templates",
                },
                {
                    "path_pattern": "/api/v1/jurisdictions/*",
                    "cache_duration": "24h",
                    "description": "Jurisdiction data",
                },
            ],
            "compression": {
                "enabled": True,
                "types": [
                    "text/html",
                    "text/css",
                    "application/javascript",
                    "application/json",
                ],
                "level": 6,
            },
            "headers": {
                "security": {
                    "X-Content-Type-Options": "nosniff",
                    "X-Frame-Options": "DENY",
                    "X-XSS-Protection": "1; mode=block",
                },
                "performance": {
                    "Cache-Control": "public, max-age=31536000",
                    "Expires": "1 year",
                },
            },
        }

    def get_asset_optimization_rules(self) -> list[Dict[str, Any]]:
        """Get asset optimization rules for legal documents."""
        return [
            {
                "asset_type": "legal_documents",
                "extensions": [".pdf", ".docx", ".doc"],
                "optimization": {
                    "compression": "gzip",
                    "cache_duration": "1h",
                    "access_control": "private",
                },
            },
            {
                "asset_type": "case_files",
                "extensions": [".zip", ".tar"],
                "optimization": {
                    "compression": "none",
                    "cache_duration": "24h",
                    "access_control": "private",
                },
            },
            {
                "asset_type": "images",
                "extensions": [".jpg", ".png", ".svg"],
                "optimization": {
                    "compression": "gzip",
                    "cache_duration": "30d",
                    "access_control": "public",
                },
            },
        ]


class ContainerOptimizer:
    """Container resource optimization for production deployment."""

    def __init__(self):
        self.resource_limits = {}
        self.scaling_config = {}

    def get_optimized_resource_limits(self) -> dict[str, Any]:
        """Get optimized container resource limits for law firm workloads."""
        return {
            "web_server": {
                "cpu": "2",
                "memory": "4Gi",
                "cpu_request": "1",
                "memory_request": "2Gi",
                "replicas": 3,
                "max_replicas": 10,
            },
            "agent_workers": {
                "cpu": "4",
                "memory": "8Gi",
                "cpu_request": "2",
                "memory_request": "4Gi",
                "replicas": 2,
                "max_replicas": 8,
            },
            "database": {
                "cpu": "8",
                "memory": "16Gi",
                "cpu_request": "4",
                "memory_request": "8Gi",
                "storage": "500Gi",
                "replicas": 1,
            },
            "redis": {
                "cpu": "2",
                "memory": "4Gi",
                "cpu_request": "1",
                "memory_request": "2Gi",
                "replicas": 3,
            },
            "background_tasks": {
                "cpu": "1",
                "memory": "2Gi",
                "cpu_request": "0.5",
                "memory_request": "1Gi",
                "replicas": 2,
                "max_replicas": 5,
            },
        }

    def get_horizontal_scaling_config(self) -> dict[str, Any]:
        """Get horizontal pod autoscaler configuration."""
        return {
            "web_server": {
                "min_replicas": 3,
                "max_replicas": 10,
                "target_cpu_utilization": 70,
                "target_memory_utilization": 80,
                "scale_up_rules": {
                    "stabilization_window": "60s",
                    "policies": [{"type": "Pods", "value": 2, "period": "60s"}],
                },
                "scale_down_rules": {
                    "stabilization_window": "300s",
                    "policies": [{"type": "Pods", "value": 1, "period": "60s"}],
                },
            },
            "agent_workers": {
                "min_replicas": 2,
                "max_replicas": 8,
                "target_cpu_utilization": 80,
                "custom_metrics": [
                    {
                        "type": "Pods",
                        "metric": "agent_queue_length",
                        "target_value": "10",
                    },
                ],
            },
        }


class NetworkOptimizer:
    """Network performance optimization for reduced latency."""

    def __init__(self):
        self.latency_targets = {
            "api_response": 200,
            "database_query": 50,
            "cache_access": 5,
        }

    def get_network_optimization_config(self) -> dict[str, Any]:
        """Get network optimization configuration."""
        return {
            "tcp_optimization": {
                "tcp_window_scaling": True,
                "tcp_timestamps": True,
                "tcp_sack": True,
                "tcp_fack": True,
                "tcp_congestion_control": "bbr",
            },
            "connection_pooling": {
                "http_keep_alive": True,
                "keep_alive_timeout": 65,
                "max_keep_alive_requests": 1000,
            },
            "dns_optimization": {
                "dns_cache_ttl": 300,
                "dns_resolver_timeout": 5,
                "prefer_ipv4": True,
            },
            "ssl_optimization": {
                "ssl_session_cache": "shared:SSL:10m",
                "ssl_session_timeout": "10m",
                "ssl_protocols": ["TLSv1.2", "TLSv1.3"],
                "ssl_ciphers": "ECDHE+AESGCM:ECDHE+CHACHA20:DHE+AESGCM",
            },
        }


class InfrastructureManager:
    """Centralized infrastructure optimization manager."""

    def __init__(self):
        self.redis = RedisOptimizer()
        self.load_balancer = LoadBalancerOptimizer()
        self.cdn = CDNOptimizer()
        self.containers = ContainerOptimizer()
        self.network = NetworkOptimizer()

    async def initialize_all_optimizations(self) -> dict[str, Any]:
        """Initialize all infrastructure optimizations."""
        results = {"timestamp": datetime.utcnow().isoformat(), "components": {}}

        # Initialize Redis HA
        results["components"]["redis"] = await self.redis.initialize_ha_redis()

        # Apply Redis optimizations
        if results["components"]["redis"]:
            redis_config = await self.redis.optimize_redis_configuration()
            results["components"]["redis_config"] = redis_config

        # Get container configurations
        results["components"]["containers"] = (
            self.containers.get_optimized_resource_limits()
        )
        results["components"]["scaling"] = (
            self.containers.get_horizontal_scaling_config()
        )

        # Get network optimizations
        results["components"]["network"] = (
            self.network.get_network_optimization_config()
        )

        # Get CDN configuration
        results["components"]["cdn"] = self.cdn.configure_cdn_optimization()

        return results

    async def get_comprehensive_metrics(self) -> dict[str, Any]:
        """Get comprehensive infrastructure metrics."""
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "redis": await self.redis.monitor_redis_performance(),
            "recommendations": self._generate_infrastructure_recommendations(),
        }

    def _generate_infrastructure_recommendations(self) -> list[str]:
        """Generate infrastructure optimization recommendations."""
        return [
            "Deploy Redis in HA mode with sentinel for production reliability",
            "Configure CDN for static assets to reduce server load",
            "Implement horizontal pod autoscaling for dynamic load handling",
            "Use connection pooling for database and external API calls",
            "Enable gzip compression for API responses",
            "Configure proper SSL/TLS optimization for security and performance",
        ]


# Global infrastructure optimizer instances
redis_optimizer = RedisOptimizer()
load_balancer_optimizer = LoadBalancerOptimizer()
cdn_optimizer = CDNOptimizer()
container_optimizer = ContainerOptimizer()
network_optimizer = NetworkOptimizer()

# Global infrastructure manager
infrastructure_manager = InfrastructureManager()

# Export public interface
__all__ = [
    "CDNOptimizer",
    "ContainerOptimizer",
    "InfrastructureManager",
    "LoadBalancerOptimizer",
    "NetworkOptimizer",
    "RedisOptimizer",
    "infrastructure_manager",
]
