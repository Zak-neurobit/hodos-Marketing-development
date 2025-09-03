"""
Configuration Health Check API Endpoint

Provides runtime validation of configuration settings, connectivity checks,
and system health status for operations teams.
"""

import asyncio
import time
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
import redis.asyncio as redis
from sqlalchemy import text

from core.config import settings
from core.database import db_manager, get_db
from core.cache import cache
from core.auth import get_current_user
from models.user import User

router = APIRouter(prefix="/config", tags=["Configuration Health"])


class HealthStatus(BaseModel):
    """Health status response model."""
    status: str  # healthy, warning, critical
    checks: Dict[str, Any]
    timestamp: datetime
    environment: str
    version: str
    uptime_seconds: Optional[float] = None


class ConfigIssue(BaseModel):
    """Configuration issue model."""
    severity: str  # error, warning, info
    component: str
    message: str
    recommendation: Optional[str] = None


class DetailedHealthResponse(BaseModel):
    """Detailed health check response."""
    status: str
    environment: str
    version: str
    timestamp: datetime
    components: Dict[str, Dict[str, Any]]
    configuration_issues: List[ConfigIssue]
    performance_metrics: Dict[str, Any]


# Track service start time for uptime calculation
SERVICE_START_TIME = time.time()


class ConfigHealthChecker:
    """Comprehensive configuration and system health checker."""

    def __init__(self):
        self.checks = {}
        self.issues = []

    async def check_database_health(self) -> Dict[str, Any]:
        """Check database connectivity and configuration."""
        try:
            start_time = time.time()
            
            # Test database connection
            async with db_manager.get_session() as session:
                result = await session.execute(text("SELECT 1 as health_check"))
                health_result = result.scalar()
            
            if health_result != 1:
                raise Exception("Database health check returned unexpected result")
            
            response_time = (time.time() - start_time) * 1000
            
            # Get pool status
            pool_status = await db_manager.get_pool_status()
            
            # Check database configuration
            config_issues = []
            if "sqlite" in settings.DATABASE_URL and settings.ENVIRONMENT == "production":
                config_issues.append("SQLite not recommended for production")
            
            return {
                "status": "healthy",
                "response_time_ms": round(response_time, 2),
                "pool_status": pool_status,
                "database_url_scheme": settings.DATABASE_URL.split("://")[0],
                "config_issues": config_issues
            }
            
        except Exception as e:
            self.issues.append(ConfigIssue(
                severity="error",
                component="database",
                message=f"Database connection failed: {str(e)}",
                recommendation="Check DATABASE_URL and ensure database is running"
            ))
            
            return {
                "status": "critical",
                "error": str(e),
                "database_url_scheme": settings.DATABASE_URL.split("://")[0] if settings.DATABASE_URL else "not_set"
            }

    async def check_redis_health(self) -> Dict[str, Any]:
        """Check Redis connectivity and configuration."""
        try:
            start_time = time.time()
            
            # Test Redis connection
            await cache.initialize()
            redis_info = await cache.get_info()
            
            response_time = (time.time() - start_time) * 1000
            
            return {
                "status": "healthy",
                "response_time_ms": round(response_time, 2),
                "redis_info": redis_info,
                "cache_stats": await self._get_cache_stats()
            }
            
        except Exception as e:
            self.issues.append(ConfigIssue(
                severity="warning",
                component="redis",
                message=f"Redis connection failed: {str(e)}",
                recommendation="Check REDIS_URL and ensure Redis is running. Caching will be disabled."
            ))
            
            return {
                "status": "warning",
                "error": str(e),
                "redis_url": settings.REDIS_URL
            }

    async def _get_cache_stats(self) -> Dict[str, Any]:
        """Get cache performance statistics."""
        try:
            return cache.stats.get_stats()
        except Exception:
            return {"error": "Unable to retrieve cache stats"}

    async def check_api_keys(self) -> Dict[str, Any]:
        """Check API key configuration and format."""
        api_keys_status = {}
        
        # Critical API keys
        critical_keys = {
            "OPENAI_API_KEY": r"sk-[a-zA-Z0-9\-_]{20,}",
            "SECRET_KEY": None  # Just check if exists and length
        }
        
        # Optional API keys
        optional_keys = {
            "STRIPE_SECRET_KEY": r"sk_(live|test)_[a-zA-Z0-9]{24,}",
            "SENDGRID_API_KEY": r"SG\.[a-zA-Z0-9\-_]{22}\.[a-zA-Z0-9\-_]{43}",
            "SENTRY_DSN": r"https://[a-zA-Z0-9]+@[^/]+/[0-9]+",
        }
        
        # Check critical keys
        for key_name, pattern in critical_keys.items():
            value = getattr(settings, key_name, "")
            if not value or value in ["your-key-here", "change-me", ""]:
                self.issues.append(ConfigIssue(
                    severity="error",
                    component="api_keys",
                    message=f"Missing or placeholder value for {key_name}",
                    recommendation=f"Set a valid {key_name} in environment variables"
                ))
                api_keys_status[key_name] = "missing"
            elif key_name == "SECRET_KEY":
                if len(value) < 32:
                    self.issues.append(ConfigIssue(
                        severity="error",
                        component="api_keys",
                        message="SECRET_KEY is too short (minimum 32 characters)",
                        recommendation="Generate a secure secret key with: python -c 'import secrets; print(secrets.token_urlsafe(64))'"
                    ))
                    api_keys_status[key_name] = "weak"
                else:
                    api_keys_status[key_name] = "configured"
            else:
                api_keys_status[key_name] = "configured"
        
        # Check optional keys
        for key_name, pattern in optional_keys.items():
            value = getattr(settings, key_name, "")
            if value and value not in ["your-key-here", "change-me", ""]:
                api_keys_status[key_name] = "configured"
            else:
                api_keys_status[key_name] = "not_set"
        
        return {
            "status": "healthy" if not any(status == "missing" for status in api_keys_status.values()) else "critical",
            "keys": api_keys_status
        }

    async def check_security_config(self) -> Dict[str, Any]:
        """Check security configuration."""
        security_issues = []
        security_status = {}
        
        # Check production security settings
        if settings.ENVIRONMENT == "production":
            if settings.DEBUG:
                security_issues.append("DEBUG is enabled in production")
            
            if not settings.SESSION_COOKIE_SECURE:
                security_issues.append("SESSION_COOKIE_SECURE should be True in production")
            
            if not settings.HSTS_ENABLED:
                security_issues.append("HSTS should be enabled in production")
        
        # Check CORS configuration
        if "*" in settings.CORS_ORIGINS:
            security_issues.append("CORS allows all origins (*) - security risk")
        
        security_status = {
            "debug_mode": settings.DEBUG,
            "secure_cookies": settings.SESSION_COOKIE_SECURE,
            "hsts_enabled": settings.HSTS_ENABLED,
            "cors_origins": len(settings.CORS_ORIGINS),
            "issues": security_issues
        }
        
        # Add issues to global issues list
        for issue in security_issues:
            self.issues.append(ConfigIssue(
                severity="warning" if settings.ENVIRONMENT != "production" else "error",
                component="security",
                message=issue,
                recommendation="Review security settings for production deployment"
            ))
        
        return {
            "status": "critical" if security_issues and settings.ENVIRONMENT == "production" else "healthy",
            "config": security_status
        }

    async def check_feature_flags(self) -> Dict[str, Any]:
        """Check feature flag configuration."""
        features = {
            "websockets": settings.ENABLE_WEBSOCKETS,
            "ai_agents": settings.ENABLE_AI_AGENTS,
            "email_marketing": settings.ENABLE_EMAIL_MARKETING,
            "social_media": settings.ENABLE_SOCIAL_MEDIA,
            "analytics": settings.ENABLE_ANALYTICS
        }
        
        # Check for feature-specific requirements
        feature_issues = []
        
        if settings.ENABLE_AI_AGENTS and not settings.OPENAI_API_KEY:
            feature_issues.append("AI agents enabled but OPENAI_API_KEY not set")
        
        if settings.ENABLE_EMAIL_MARKETING and not getattr(settings, "SENDGRID_API_KEY", ""):
            feature_issues.append("Email marketing enabled but SENDGRID_API_KEY not set")
        
        return {
            "status": "warning" if feature_issues else "healthy",
            "enabled_features": features,
            "issues": feature_issues
        }

    async def get_performance_metrics(self) -> Dict[str, Any]:
        """Get system performance metrics."""
        try:
            import psutil
            
            return {
                "cpu_percent": psutil.cpu_percent(interval=1),
                "memory_percent": psutil.virtual_memory().percent,
                "disk_usage_percent": psutil.disk_usage('/').percent,
                "uptime_seconds": time.time() - SERVICE_START_TIME
            }
        except ImportError:
            return {
                "uptime_seconds": time.time() - SERVICE_START_TIME,
                "note": "Install psutil for detailed system metrics"
            }

    async def run_all_checks(self) -> DetailedHealthResponse:
        """Run all health checks and return comprehensive status."""
        self.checks = {}
        self.issues = []
        
        # Run all checks concurrently
        checks_coroutines = {
            "database": self.check_database_health(),
            "redis": self.check_redis_health(),
            "api_keys": self.check_api_keys(),
            "security": self.check_security_config(),
            "features": self.check_feature_flags()
        }
        
        # Execute all checks
        for name, coro in checks_coroutines.items():
            try:
                self.checks[name] = await coro
            except Exception as e:
                self.checks[name] = {
                    "status": "critical",
                    "error": f"Health check failed: {str(e)}"
                }
                self.issues.append(ConfigIssue(
                    severity="error",
                    component=name,
                    message=f"Health check failed: {str(e)}",
                    recommendation="Check service configuration and connectivity"
                ))
        
        # Get performance metrics
        performance_metrics = await self.get_performance_metrics()
        
        # Determine overall status
        overall_status = "healthy"
        if any(check.get("status") == "critical" for check in self.checks.values()):
            overall_status = "critical"
        elif any(check.get("status") == "warning" for check in self.checks.values()):
            overall_status = "warning"
        
        return DetailedHealthResponse(
            status=overall_status,
            environment=settings.ENVIRONMENT,
            version=settings.VERSION,
            timestamp=datetime.now(timezone.utc),
            components=self.checks,
            configuration_issues=self.issues,
            performance_metrics=performance_metrics
        )


# Initialize health checker
health_checker = ConfigHealthChecker()


@router.get("/health", response_model=HealthStatus)
async def get_basic_health():
    """
    Basic health check endpoint - fast response for load balancers.
    
    Returns simple status without detailed checks.
    """
    try:
        # Quick database ping
        async with db_manager.get_session() as session:
            await session.execute(text("SELECT 1"))
        
        return HealthStatus(
            status="healthy",
            checks={"basic": "ok"},
            timestamp=datetime.now(timezone.utc),
            environment=settings.ENVIRONMENT,
            version=settings.VERSION,
            uptime_seconds=time.time() - SERVICE_START_TIME
        )
    except Exception as e:
        return HealthStatus(
            status="critical",
            checks={"basic": f"failed: {str(e)}"},
            timestamp=datetime.now(timezone.utc),
            environment=settings.ENVIRONMENT,
            version=settings.VERSION,
            uptime_seconds=time.time() - SERVICE_START_TIME
        )


@router.get("/health/detailed", response_model=DetailedHealthResponse)
async def get_detailed_health():
    """
    Detailed health check with comprehensive system validation.
    
    Includes database, Redis, API keys, security settings, and performance metrics.
    Use for monitoring dashboards and deployment validation.
    """
    return await health_checker.run_all_checks()


@router.get("/health/security")
async def get_security_health(current_user: User = Depends(get_current_user)):
    """
    Security-focused health check - requires authentication.
    
    Provides detailed security configuration validation.
    """
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required for security health check"
        )
    
    checker = ConfigHealthChecker()
    security_check = await checker.check_security_config()
    api_keys_check = await checker.check_api_keys()
    
    return {
        "security": security_check,
        "api_keys": api_keys_check,
        "recommendations": [
            "Use environment-specific .env files",
            "Rotate API keys regularly",
            "Enable all security headers in production",
            "Use strong passwords for database connections",
            "Set up proper CORS origins",
            "Enable HTTPS in production"
        ]
    }


@router.get("/config/validate")
async def validate_environment():
    """
    Run environment validation script programmatically.
    
    Useful for deployment pipelines and CI/CD validation.
    """
    try:
        # Import and run the validation script
        import sys
        from pathlib import Path
        
        # Add scripts directory to path
        scripts_path = Path(__file__).parent.parent / "scripts"
        sys.path.insert(0, str(scripts_path))
        
        from validate_env import EnvironmentValidator
        
        validator = EnvironmentValidator()
        
        # Run validation checks
        validator.check_required_variables(settings.ENVIRONMENT)
        validator.check_security_issues()
        validator.check_database_configuration()
        validator.check_redis_configuration()
        validator.check_api_keys()
        
        return {
            "status": "passed" if not validator.errors and not validator.security_issues else "failed",
            "environment": settings.ENVIRONMENT,
            "errors": validator.errors,
            "warnings": validator.warnings,
            "security_issues": validator.security_issues,
            "timestamp": datetime.now(timezone.utc)
        }
        
    except Exception as e:
        return {
            "status": "error",
            "message": f"Validation failed: {str(e)}",
            "timestamp": datetime.now(timezone.utc)
        }


@router.get("/config/info")
async def get_config_info():
    """
    Get non-sensitive configuration information.
    
    Useful for debugging and deployment verification.
    """
    return {
        "environment": settings.ENVIRONMENT,
        "version": settings.VERSION,
        "debug_mode": settings.DEBUG,
        "database_type": settings.DATABASE_URL.split("://")[0] if settings.DATABASE_URL else "not_set",
        "features": {
            "websockets": settings.ENABLE_WEBSOCKETS,
            "ai_agents": settings.ENABLE_AI_AGENTS,
            "email_marketing": settings.ENABLE_EMAIL_MARKETING,
            "social_media": settings.ENABLE_SOCIAL_MEDIA,
            "analytics": settings.ENABLE_ANALYTICS
        },
        "security": {
            "hsts_enabled": settings.HSTS_ENABLED,
            "secure_cookies": settings.SESSION_COOKIE_SECURE,
            "cors_origins_count": len(settings.CORS_ORIGINS)
        },
        "timestamp": datetime.now(timezone.utc)
    }


# Health check endpoints for different use cases
@router.get("/health/ready")
async def readiness_check():
    """Kubernetes readiness probe - checks if service can accept traffic."""
    try:
        # Check critical services
        async with db_manager.get_session() as session:
            await session.execute(text("SELECT 1"))
        
        # Check if critical config is set
        if not settings.SECRET_KEY or settings.SECRET_KEY == "your-secret-key-here":
            raise Exception("SECRET_KEY not configured")
        
        return {"status": "ready", "timestamp": datetime.now(timezone.utc)}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Service not ready: {str(e)}"
        )


@router.get("/health/live")
async def liveness_check():
    """Kubernetes liveness probe - checks if service is running."""
    return {
        "status": "alive", 
        "timestamp": datetime.now(timezone.utc),
        "uptime": time.time() - SERVICE_START_TIME
    }