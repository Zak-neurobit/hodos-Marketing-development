"""Circuit Breaker Configuration Management.

Centralized configuration for all circuit breakers in the HODOS Marketing system.
Provides per-service configuration, environment-specific settings, and dynamic updates.
"""

from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict
from enum import Enum
import os
import json
from pathlib import Path

from core.circuit_breaker import CircuitBreakerConfig
from core.config import settings
from core.monitoring import logger


class ServiceType(Enum):
    """Supported service types for circuit breakers."""
    HTTP_API = "http_api"
    DATABASE = "database"
    CACHE = "cache"
    MESSAGE_QUEUE = "message_queue"
    EMAIL = "email"
    SMS = "sms"
    WEBHOOK = "webhook"
    ANALYTICS = "analytics"
    AI_SERVICE = "ai_service"


@dataclass
class PlatformCircuitConfig:
    """Platform-specific circuit breaker configuration."""
    # Google Ads API
    google_ads_api: CircuitBreakerConfig
    google_ads_reporting: CircuitBreakerConfig
    
    # Facebook Marketing API
    facebook_marketing_api: CircuitBreakerConfig
    facebook_insights_api: CircuitBreakerConfig
    
    # GoHighLevel API
    ghl_api: CircuitBreakerConfig
    ghl_webhooks: CircuitBreakerConfig
    
    # Email Services
    sendgrid_api: CircuitBreakerConfig
    email_delivery: CircuitBreakerConfig
    
    # SMS Gateways
    sms_primary: CircuitBreakerConfig
    sms_fallback: CircuitBreakerConfig
    
    # Other Platform APIs
    tiktok_ads_api: CircuitBreakerConfig
    linkedin_ads_api: CircuitBreakerConfig
    twitter_ads_api: CircuitBreakerConfig
    pinterest_ads_api: CircuitBreakerConfig
    youtube_ads_api: CircuitBreakerConfig
    
    # Infrastructure Services
    database_primary: CircuitBreakerConfig
    database_readonly: CircuitBreakerConfig
    redis_cache: CircuitBreakerConfig
    elasticsearch: CircuitBreakerConfig
    
    # AI Services
    openai_api: CircuitBreakerConfig
    anthropic_api: CircuitBreakerConfig
    elevenlabs_api: CircuitBreakerConfig
    
    # Analytics & Monitoring
    analytics_api: CircuitBreakerConfig
    sentry_api: CircuitBreakerConfig
    
    # External Webhooks
    webhook_outbound: CircuitBreakerConfig
    webhook_inbound: CircuitBreakerConfig


class CircuitBreakerConfigManager:
    """Manager for circuit breaker configurations."""
    
    def __init__(self):
        self.configs: Dict[str, CircuitBreakerConfig] = {}
        self.environment = settings.ENVIRONMENT
        self._config_file_path = self._get_config_file_path()
        self._load_default_configs()
        self._load_custom_configs()
    
    def _get_config_file_path(self) -> Path:
        """Get configuration file path based on environment."""
        config_dir = Path(__file__).parent.parent / "config"
        config_dir.mkdir(exist_ok=True)
        return config_dir / f"circuit_breaker_{self.environment}.json"
    
    def _load_default_configs(self):
        """Load default circuit breaker configurations."""
        # Production configurations (conservative)
        if self.environment == "production":
            self.configs.update({
                # Google Ads API - High reliability required
                "google_ads_api": CircuitBreakerConfig(
                    name="google_ads_api",
                    service_type="http_api",
                    failure_threshold=3,
                    recovery_timeout=120,
                    success_threshold=3,
                    timeout=45.0,
                    exponential_backoff=True,
                    max_backoff_time=600,
                    health_check_enabled=True,
                    health_check_interval=60,
                ),
                "google_ads_reporting": CircuitBreakerConfig(
                    name="google_ads_reporting",
                    service_type="http_api",
                    failure_threshold=5,
                    recovery_timeout=180,
                    success_threshold=2,
                    timeout=120.0,
                    exponential_backoff=True,
                    max_backoff_time=1800,
                ),
                
                # Facebook Marketing API - Rate limit aware
                "facebook_marketing_api": CircuitBreakerConfig(
                    name="facebook_marketing_api",
                    service_type="http_api",
                    failure_threshold=3,
                    recovery_timeout=300,  # 5 minutes for rate limits
                    success_threshold=2,
                    timeout=30.0,
                    exponential_backoff=True,
                    max_backoff_time=3600,
                    health_check_enabled=True,
                ),
                "facebook_insights_api": CircuitBreakerConfig(
                    name="facebook_insights_api",
                    service_type="http_api",
                    failure_threshold=5,
                    recovery_timeout=600,  # 10 minutes for insights
                    success_threshold=2,
                    timeout=180.0,
                ),
                
                # GoHighLevel API
                "ghl_api": CircuitBreakerConfig(
                    name="ghl_api",
                    service_type="http_api",
                    failure_threshold=4,
                    recovery_timeout=180,
                    success_threshold=2,
                    timeout=60.0,
                    exponential_backoff=True,
                    health_check_enabled=True,
                    health_check_interval=120,
                ),
                "ghl_webhooks": CircuitBreakerConfig(
                    name="ghl_webhooks",
                    service_type="webhook",
                    failure_threshold=10,
                    recovery_timeout=60,
                    success_threshold=1,
                    timeout=15.0,
                    half_open_max_calls=5,
                ),
                
                # Email Services
                "sendgrid_api": CircuitBreakerConfig(
                    name="sendgrid_api",
                    service_type="email",
                    failure_threshold=3,
                    recovery_timeout=300,
                    success_threshold=2,
                    timeout=30.0,
                    exponential_backoff=True,
                    max_backoff_time=1800,
                    health_check_enabled=True,
                ),
                "email_delivery": CircuitBreakerConfig(
                    name="email_delivery",
                    service_type="email",
                    failure_threshold=5,
                    recovery_timeout=60,
                    success_threshold=1,
                    timeout=45.0,
                ),
                
                # SMS Services
                "sms_primary": CircuitBreakerConfig(
                    name="sms_primary",
                    service_type="sms",
                    failure_threshold=3,
                    recovery_timeout=120,
                    success_threshold=2,
                    timeout=20.0,
                    exponential_backoff=True,
                    health_check_enabled=True,
                ),
                "sms_fallback": CircuitBreakerConfig(
                    name="sms_fallback",
                    service_type="sms",
                    failure_threshold=5,
                    recovery_timeout=60,
                    success_threshold=1,
                    timeout=15.0,
                ),
                
                # Other Platform APIs
                "tiktok_ads_api": CircuitBreakerConfig(
                    name="tiktok_ads_api",
                    service_type="http_api",
                    failure_threshold=4,
                    recovery_timeout=300,
                    success_threshold=2,
                    timeout=60.0,
                    exponential_backoff=True,
                ),
                "linkedin_ads_api": CircuitBreakerConfig(
                    name="linkedin_ads_api",
                    service_type="http_api",
                    failure_threshold=4,
                    recovery_timeout=240,
                    success_threshold=2,
                    timeout=45.0,
                ),
                "twitter_ads_api": CircuitBreakerConfig(
                    name="twitter_ads_api",
                    service_type="http_api",
                    failure_threshold=5,
                    recovery_timeout=180,
                    success_threshold=2,
                    timeout=30.0,
                ),
                "pinterest_ads_api": CircuitBreakerConfig(
                    name="pinterest_ads_api",
                    service_type="http_api",
                    failure_threshold=4,
                    recovery_timeout=300,
                    success_threshold=2,
                    timeout=60.0,
                ),
                "youtube_ads_api": CircuitBreakerConfig(
                    name="youtube_ads_api",
                    service_type="http_api",
                    failure_threshold=3,
                    recovery_timeout=180,
                    success_threshold=2,
                    timeout=90.0,
                ),
                
                # Infrastructure Services
                "database_primary": CircuitBreakerConfig(
                    name="database_primary",
                    service_type="database",
                    failure_threshold=2,  # Very low tolerance
                    recovery_timeout=30,
                    success_threshold=3,
                    timeout=10.0,
                    exponential_backoff=True,
                    max_backoff_time=300,
                    health_check_enabled=True,
                    health_check_interval=30,
                ),
                "database_readonly": CircuitBreakerConfig(
                    name="database_readonly",
                    service_type="database",
                    failure_threshold=3,
                    recovery_timeout=60,
                    success_threshold=2,
                    timeout=15.0,
                    health_check_enabled=True,
                ),
                "redis_cache": CircuitBreakerConfig(
                    name="redis_cache",
                    service_type="cache",
                    failure_threshold=5,
                    recovery_timeout=30,
                    success_threshold=1,
                    timeout=5.0,
                    health_check_enabled=True,
                    health_check_interval=15,
                ),
                "elasticsearch": CircuitBreakerConfig(
                    name="elasticsearch",
                    service_type="analytics",
                    failure_threshold=4,
                    recovery_timeout=120,
                    success_threshold=2,
                    timeout=30.0,
                ),
                
                # AI Services
                "openai_api": CircuitBreakerConfig(
                    name="openai_api",
                    service_type="ai_service",
                    failure_threshold=4,
                    recovery_timeout=180,
                    success_threshold=2,
                    timeout=120.0,
                    exponential_backoff=True,
                    max_backoff_time=1800,
                    health_check_enabled=True,
                ),
                "anthropic_api": CircuitBreakerConfig(
                    name="anthropic_api",
                    service_type="ai_service",
                    failure_threshold=4,
                    recovery_timeout=120,
                    success_threshold=2,
                    timeout=90.0,
                ),
                "elevenlabs_api": CircuitBreakerConfig(
                    name="elevenlabs_api",
                    service_type="ai_service",
                    failure_threshold=5,
                    recovery_timeout=240,
                    success_threshold=2,
                    timeout=60.0,
                ),
                
                # Analytics & Monitoring
                "analytics_api": CircuitBreakerConfig(
                    name="analytics_api",
                    service_type="analytics",
                    failure_threshold=6,
                    recovery_timeout=120,
                    success_threshold=2,
                    timeout=45.0,
                ),
                "sentry_api": CircuitBreakerConfig(
                    name="sentry_api",
                    service_type="analytics",
                    failure_threshold=8,
                    recovery_timeout=60,
                    success_threshold=1,
                    timeout=15.0,
                ),
                
                # External Webhooks
                "webhook_outbound": CircuitBreakerConfig(
                    name="webhook_outbound",
                    service_type="webhook",
                    failure_threshold=5,
                    recovery_timeout=60,
                    success_threshold=1,
                    timeout=20.0,
                    half_open_max_calls=3,
                ),
                "webhook_inbound": CircuitBreakerConfig(
                    name="webhook_inbound",
                    service_type="webhook",
                    failure_threshold=10,
                    recovery_timeout=30,
                    success_threshold=1,
                    timeout=10.0,
                ),
            })
        
        # Development configurations (more lenient)
        elif self.environment == "development":
            self.configs.update({
                # More relaxed settings for development
                name: CircuitBreakerConfig(
                    name=name,
                    service_type=config.service_type,
                    failure_threshold=config.failure_threshold + 2,
                    recovery_timeout=max(30, config.recovery_timeout // 2),
                    success_threshold=max(1, config.success_threshold - 1),
                    timeout=config.timeout + 30,
                    exponential_backoff=False,  # Faster recovery in dev
                    health_check_enabled=False,  # Disable health checks in dev
                )
                for name, config in self._get_production_configs().items()
            })
        
        # Testing configurations (very lenient)
        else:  # test environment
            self.configs.update({
                name: CircuitBreakerConfig(
                    name=name,
                    service_type=config.service_type,
                    failure_threshold=10,
                    recovery_timeout=5,
                    success_threshold=1,
                    timeout=60.0,
                    exponential_backoff=False,
                    health_check_enabled=False,
                )
                for name, config in self._get_production_configs().items()
            })
        
        logger.info(
            f"Loaded {len(self.configs)} default circuit breaker configurations",
            extra={
                "environment": self.environment,
                "config_count": len(self.configs),
            }
        )
    
    def _get_production_configs(self) -> Dict[str, CircuitBreakerConfig]:
        """Get production configuration template."""
        # This is a reference copy for generating dev/test configs
        return {
            "google_ads_api": CircuitBreakerConfig(
                name="google_ads_api",
                service_type="http_api",
                failure_threshold=3,
                recovery_timeout=120,
                success_threshold=3,
                timeout=45.0,
            ),
            # Add other configs here as needed for dev/test variations
        }
    
    def _load_custom_configs(self):
        """Load custom configurations from file if available."""
        if not self._config_file_path.exists():
            logger.info(f"No custom config file found at {self._config_file_path}")
            return
        
        try:
            with open(self._config_file_path, 'r') as f:
                custom_configs = json.load(f)
            
            for name, config_data in custom_configs.items():
                try:
                    # Convert dict to CircuitBreakerConfig
                    self.configs[name] = CircuitBreakerConfig(**config_data)
                    logger.info(f"Loaded custom config for {name}")
                except Exception as e:
                    logger.error(
                        f"Failed to load custom config for {name}",
                        extra={"error": str(e), "config_data": config_data}
                    )
        
        except Exception as e:
            logger.error(
                f"Failed to load custom configurations",
                extra={"file": str(self._config_file_path), "error": str(e)}
            )
    
    def get_config(self, service_name: str) -> CircuitBreakerConfig:
        """Get configuration for a service."""
        if service_name not in self.configs:
            logger.warning(
                f"No configuration found for service {service_name}, using default",
                extra={"service": service_name}
            )
            return CircuitBreakerConfig(name=service_name)
        
        return self.configs[service_name]
    
    def update_config(self, service_name: str, config: CircuitBreakerConfig):
        """Update configuration for a service."""
        old_config = self.configs.get(service_name)
        self.configs[service_name] = config
        
        logger.info(
            f"Updated circuit breaker configuration for {service_name}",
            extra={
                "service": service_name,
                "old_config": asdict(old_config) if old_config else None,
                "new_config": asdict(config),
            }
        )
    
    def save_custom_configs(self):
        """Save current configurations to file."""
        try:
            custom_configs = {
                name: asdict(config)
                for name, config in self.configs.items()
            }
            
            with open(self._config_file_path, 'w') as f:
                json.dump(custom_configs, f, indent=2, default=str)
            
            logger.info(
                f"Saved {len(custom_configs)} configurations to file",
                extra={"file": str(self._config_file_path)}
            )
        
        except Exception as e:
            logger.error(
                f"Failed to save configurations",
                extra={"file": str(self._config_file_path), "error": str(e)}
            )
    
    def get_all_configs(self) -> Dict[str, CircuitBreakerConfig]:
        """Get all configurations."""
        return self.configs.copy()
    
    def get_configs_by_service_type(self, service_type: str) -> Dict[str, CircuitBreakerConfig]:
        """Get configurations filtered by service type."""
        return {
            name: config
            for name, config in self.configs.items()
            if config.service_type == service_type
        }
    
    def validate_configs(self) -> Dict[str, list]:
        """Validate all configurations and return issues."""
        issues = {}
        
        for name, config in self.configs.items():
            config_issues = []
            
            # Validate thresholds
            if config.failure_threshold <= 0:
                config_issues.append("failure_threshold must be positive")
            
            if config.success_threshold <= 0:
                config_issues.append("success_threshold must be positive")
            
            if config.recovery_timeout <= 0:
                config_issues.append("recovery_timeout must be positive")
            
            if config.timeout <= 0:
                config_issues.append("timeout must be positive")
            
            # Validate backoff settings
            if config.exponential_backoff:
                if config.max_backoff_time <= config.recovery_timeout:
                    config_issues.append("max_backoff_time should be greater than recovery_timeout")
                
                if config.backoff_multiplier <= 1.0:
                    config_issues.append("backoff_multiplier should be greater than 1.0")
            
            # Validate health check settings
            if config.health_check_enabled:
                if config.health_check_interval <= 0:
                    config_issues.append("health_check_interval must be positive when enabled")
                
                if config.health_check_timeout <= 0:
                    config_issues.append("health_check_timeout must be positive when enabled")
                
                if config.health_check_timeout >= config.health_check_interval:
                    config_issues.append("health_check_timeout should be less than health_check_interval")
            
            # Validate half-open settings
            if config.half_open_max_calls <= 0:
                config_issues.append("half_open_max_calls must be positive")
            
            if config_issues:
                issues[name] = config_issues
        
        return issues
    
    def get_dashboard_data(self) -> Dict[str, Any]:
        """Get configuration data for dashboard display."""
        configs_by_type = {}
        
        for config in self.configs.values():
            service_type = config.service_type
            if service_type not in configs_by_type:
                configs_by_type[service_type] = []
            
            configs_by_type[service_type].append({
                "name": config.name,
                "failure_threshold": config.failure_threshold,
                "recovery_timeout": config.recovery_timeout,
                "success_threshold": config.success_threshold,
                "timeout": config.timeout,
                "exponential_backoff": config.exponential_backoff,
                "health_check_enabled": config.health_check_enabled,
            })
        
        return {
            "environment": self.environment,
            "total_configs": len(self.configs),
            "configs_by_type": configs_by_type,
            "validation_issues": self.validate_configs(),
        }


# Global configuration manager
circuit_config_manager = CircuitBreakerConfigManager()


def get_circuit_config(service_name: str) -> CircuitBreakerConfig:
    """Get circuit breaker configuration for a service."""
    return circuit_config_manager.get_config(service_name)


def update_circuit_config(service_name: str, **config_updates):
    """Update circuit breaker configuration for a service."""
    current_config = circuit_config_manager.get_config(service_name)
    
    # Create new config with updates
    config_dict = asdict(current_config)
    config_dict.update(config_updates)
    
    new_config = CircuitBreakerConfig(**config_dict)
    circuit_config_manager.update_config(service_name, new_config)
    
    return new_config


# Platform-specific configuration helpers

def get_google_ads_config() -> CircuitBreakerConfig:
    """Get Google Ads API circuit breaker configuration."""
    return get_circuit_config("google_ads_api")


def get_facebook_ads_config() -> CircuitBreakerConfig:
    """Get Facebook Marketing API circuit breaker configuration."""
    return get_circuit_config("facebook_marketing_api")


def get_ghl_config() -> CircuitBreakerConfig:
    """Get GoHighLevel API circuit breaker configuration."""
    return get_circuit_config("ghl_api")


def get_email_config() -> CircuitBreakerConfig:
    """Get email service circuit breaker configuration."""
    return get_circuit_config("sendgrid_api")


def get_sms_config() -> CircuitBreakerConfig:
    """Get SMS service circuit breaker configuration."""
    return get_circuit_config("sms_primary")


def get_database_config() -> CircuitBreakerConfig:
    """Get database circuit breaker configuration."""
    return get_circuit_config("database_primary")


def get_redis_config() -> CircuitBreakerConfig:
    """Get Redis cache circuit breaker configuration."""
    return get_circuit_config("redis_cache")


def get_openai_config() -> CircuitBreakerConfig:
    """Get OpenAI API circuit breaker configuration."""
    return get_circuit_config("openai_api")


# Export
__all__ = [
    "ServiceType",
    "PlatformCircuitConfig", 
    "CircuitBreakerConfigManager",
    "circuit_config_manager",
    "get_circuit_config",
    "update_circuit_config",
    "get_google_ads_config",
    "get_facebook_ads_config",
    "get_ghl_config",
    "get_email_config",
    "get_sms_config",
    "get_database_config",
    "get_redis_config",
    "get_openai_config",
]