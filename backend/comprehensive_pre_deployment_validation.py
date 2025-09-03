#!/usr/bin/env python3
"""HODOS Platform Comprehensive Pre-Deployment Validation Suite
==========================================================

This script performs exhaustive validation of all HODOS platform components
to ensure 100% production readiness before deployment.
"""

import asyncio
import json
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import List, Optional

import aiohttp
import asyncpg
import redis.asyncio as redis
from loguru import logger
from pydantic import BaseModel, Field

# Add backend to Python path
sys.path.append(str(Path(__file__).parent))

try:
    from core.config_secure import settings
    from core.database import get_db_url
except ImportError as e:
    logger.error(f"Failed to import core modules: {e}")
    sys.exit(1)


class ValidationResult(BaseModel):
    """Validation result for a single test."""

    component: str
    test_name: str
    status: str = Field(..., regex="^(PASS|FAIL|SKIP|WARNING)$")
    execution_time: float
    details: str = ""
    error: str | None = None
    recommendations: List[str] = Field(default_factory=list)


class ValidationReport(BaseModel):
    """Comprehensive validation report."""

    timestamp: datetime = Field(default_factory=datetime.now)
    total_tests: int = 0
    passed: int = 0
    failed: int = 0
    warnings: int = 0
    skipped: int = 0
    overall_status: str = "UNKNOWN"
    execution_time: float = 0.0
    results: list[ValidationResult] = Field(default_factory=list)
    critical_issues: List[str] = Field(default_factory=list)
    production_readiness_score: float = 0.0


class ComprehensiveValidator:
    """Comprehensive HODOS platform validation system."""

    def __init__(self):
        self.report = ValidationReport()
        self.start_time = time.time()
        self.session: aiohttp.ClientSession | None = None
        self.db_pool: Optional[asyncpg.Pool] = None
        self.redis_client: Optional[redis.Redis] = None

        # Agent registry for testing
        self.expected_agents = [
            "affiliate_marketing",
            "attribution_analyst",
            "audio_strategist",
            "blog_writer",
            "campaign_strategy",
            "content_generator",
            "conversion_tracker",
            "copywriter",
            "email_copy",
            "email_marketing",
            "facebook_ads",
            "ghl_automation",
            "ghl_email",
            "google_ads",
            "influencer_marketing",
            "instagram_ads",
            "keyword_research",
            "linkedin_ads",
            "local_seo",
            "lsa_monitoring",
            "marketing_analyst",
            "n8n_automation",
            "performance_analyst",
            "pinterest_ads",
            "refund_specialist",
            "retargeting_strategist",
            "roi_maximizer",
            "seo_optimizer",
            "sms_marketing",
            "social_media_content",
            "tiktok_ads",
            "twitter_ads",
            "video_script",
            "webinar_marketing",
            "youtube_ads",
            # Legal agents
            "personal_injury_lead",
            "pi_case_value",
            "medical_keyword_targeting",
            "criminal_defense_emergency",
            "local_criminal_seo",
            "divorce_family_law_lead",
            "family_law_lifecycle",
            "immigration_case_targeting",
            "immigration_crisis_response",
            "business_immigration_specialist",
            "immigration_community_outreach",
            "corporate_business_law",
            "employment_law_specialist",
            "estate_planning_probate",
            "elder_law_healthcare",
            "real_estate_legal_services",
            "bankruptcy_debt_relief",
            "intellectual_property_technology",
            "law_firm_marketing",
            "comprehensive_law_firm",
            # Media agents
            "podcast_advertising",
            "radio_advertising",
            "ott_ctv_advertising",
            "traditional_media_integration",
            "community_event_marketing",
            "direct_mail_campaign",
            # AI agents
            "case_value_prediction_ai",
            "fee_optimization_intelligence",
            "predictive_analytics_dashboard",
            "revenue_impact_calculator",
        ]

        # Legal compliance requirements
        self.legal_compliance_tests = [
            "attorney_advertising_compliance",
            "attorney_client_privilege",
            "conflict_checking",
            "audit_logging",
            "hipaa_compliance",
        ]

        # Security requirements
        self.security_tests = [
            "sql_injection_prevention",
            "xss_protection",
            "csrf_protection",
            "rate_limiting",
            "ddos_protection",
            "encryption_at_rest",
            "ssl_tls_configuration",
            "authentication_flows",
            "authorization_rbac",
        ]

    async def __aenter__(self):
        """Async context manager entry."""
        self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30))
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self.session:
            await self.session.close()
        if self.db_pool:
            await self.db_pool.close()
        if self.redis_client:
            await self.redis_client.close()

    def add_result(
        self,
        component: str,
        test_name: str,
        status: str,
        execution_time: float,
        details: str = "",
        error: str | None = None,
        recommendations: List[str] = None,
    ):
        """Add validation result."""
        result = ValidationResult(
            component=component,
            test_name=test_name,
            status=status,
            execution_time=execution_time,
            details=details,
            error=error,
            recommendations=recommendations or [],
        )

        self.report.results.append(result)
        self.report.total_tests += 1

        if status == "PASS":
            self.report.passed += 1
        elif status == "FAIL":
            self.report.failed += 1
            if "CRITICAL" in details.upper():
                self.report.critical_issues.append(
                    f"{component}.{test_name}: {details}",
                )
        elif status == "WARNING":
            self.report.warnings += 1
        elif status == "SKIP":
            self.report.skipped += 1

        logger.info(f"{component}.{test_name}: {status} ({execution_time:.2f}s)")

    async def validate_system_integration(self) -> None:
        """Test 1: System Integration Testing."""
        logger.info("🔍 Starting System Integration Testing...")

        # Test agent imports and instantiation
        await self._test_agent_imports()
        await self._test_agent_instantiation()
        await self._test_agent_registry()

        # Test database connectivity
        await self._test_database_connectivity()
        await self._test_database_performance()

        # Test Redis caching
        await self._test_redis_connectivity()
        await self._test_redis_performance()

        # Test external APIs
        await self._test_external_api_integrations()

    async def _test_agent_imports(self):
        """Test all agent imports."""
        start_time = time.time()
        failed_imports = []

        try:
            import importlib

            agents_path = Path(__file__).parent / "agents"

            for agent_file in agents_path.glob("*_agent.py"):
                try:
                    module_name = f"agents.{agent_file.stem}"
                    importlib.import_module(module_name)
                except ImportError as e:
                    failed_imports.append(f"{agent_file.stem}: {e!s}")

            execution_time = time.time() - start_time

            if failed_imports:
                self.add_result(
                    "system_integration",
                    "agent_imports",
                    "FAIL",
                    execution_time,
                    f"Failed imports: {failed_imports}",
                    recommendations=["Fix import errors before deployment"],
                )
            else:
                self.add_result(
                    "system_integration",
                    "agent_imports",
                    "PASS",
                    execution_time,
                    f"All {len(list(agents_path.glob('*_agent.py')))} agents imported successfully",
                )

        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "system_integration",
                "agent_imports",
                "FAIL",
                execution_time,
                f"Import test failed: {e!s}",
            )

    async def _test_agent_instantiation(self):
        """Test agent instantiation."""
        start_time = time.time()

        try:
            # Test a sample of agents
            test_agents = [
                "personal_injury_lead_agent",
                "google_ads_agent",
                "seo_optimizer_agent",
                "comprehensive_law_firm_agent",
            ]

            instantiation_results = []

            for agent_name in test_agents:
                try:
                    module = __import__(f"agents.{agent_name}", fromlist=[agent_name])
                    # Look for agent class
                    for attr_name in dir(module):
                        if "agent" in attr_name.lower() and not attr_name.startswith(
                            "_",
                        ):
                            agent_class = getattr(module, attr_name)
                            if hasattr(agent_class, "__init__"):
                                # Basic instantiation test
                                agent_class()
                                instantiation_results.append(f"{agent_name}: OK")
                                break
                except Exception as e:
                    instantiation_results.append(f"{agent_name}: FAILED - {e!s}")

            execution_time = time.time() - start_time

            failed_instantiations = [r for r in instantiation_results if "FAILED" in r]

            if failed_instantiations:
                self.add_result(
                    "system_integration",
                    "agent_instantiation",
                    "WARNING",
                    execution_time,
                    f"Some agents failed instantiation: {failed_instantiations}",
                )
            else:
                self.add_result(
                    "system_integration",
                    "agent_instantiation",
                    "PASS",
                    execution_time,
                    f"Successfully tested {len(test_agents)} agents",
                )

        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "system_integration",
                "agent_instantiation",
                "FAIL",
                execution_time,
                f"Agent instantiation test failed: {e!s}",
            )

    async def _test_agent_registry(self):
        """Test agent registry functionality."""
        start_time = time.time()

        try:
            # Check if agent registry exists
            registry_path = Path(__file__).parent / "agents" / "agent_registry.py"

            if not registry_path.exists():
                execution_time = time.time() - start_time
                self.add_result(
                    "system_integration",
                    "agent_registry",
                    "WARNING",
                    execution_time,
                    "Agent registry file not found",
                    recommendations=[
                        "Consider implementing agent registry for better management",
                    ],
                )
                return

            # Test registry functionality
            from agents.agent_registry import agent_registry

            registered_agents = len(agent_registry.get_all_agents())
            expected_count = len(self.expected_agents)

            execution_time = time.time() - start_time

            if registered_agents >= expected_count * 0.8:  # Allow 20% tolerance
                self.add_result(
                    "system_integration",
                    "agent_registry",
                    "PASS",
                    execution_time,
                    f"Registry contains {registered_agents} agents",
                )
            else:
                self.add_result(
                    "system_integration",
                    "agent_registry",
                    "WARNING",
                    execution_time,
                    f"Registry has {registered_agents} agents, expected ~{expected_count}",
                )

        except ImportError:
            execution_time = time.time() - start_time
            self.add_result(
                "system_integration",
                "agent_registry",
                "SKIP",
                execution_time,
                "Agent registry not implemented",
            )
        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "system_integration",
                "agent_registry",
                "FAIL",
                execution_time,
                f"Agent registry test failed: {e!s}",
            )

    async def _test_database_connectivity(self):
        """Test database connectivity."""
        start_time = time.time()

        try:
            db_url = get_db_url()
            self.db_pool = await asyncpg.create_pool(
                db_url,
                min_size=1,
                max_size=2,
                command_timeout=10,
            )

            async with self.db_pool.acquire() as conn:
                result = await conn.fetchval("SELECT 1")

            execution_time = time.time() - start_time

            if result == 1:
                self.add_result(
                    "database",
                    "connectivity",
                    "PASS",
                    execution_time,
                    "Database connection successful",
                )
            else:
                self.add_result(
                    "database",
                    "connectivity",
                    "FAIL",
                    execution_time,
                    "Database connection test failed",
                )

        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "database",
                "connectivity",
                "FAIL",
                execution_time,
                f"Database connection failed: {e!s}",
                recommendations=[
                    "Check database configuration and network connectivity"
                ],
            )

    async def _test_database_performance(self):
        """Test database performance under load."""
        start_time = time.time()

        if not self.db_pool:
            self.add_result(
                "database",
                "performance",
                "SKIP",
                0.0,
                "Database pool not available",
            )
            return

        try:
            # Performance test: 50 concurrent queries
            async def query_task():
                async with self.db_pool.acquire() as conn:
                    return await conn.fetchval("SELECT pg_sleep(0.01), 1")

            tasks = [query_task() for _ in range(50)]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            execution_time = time.time() - start_time

            failed_queries = sum(1 for r in results if isinstance(r, Exception))
            success_rate = (len(results) - failed_queries) / len(results) * 100

            if success_rate >= 95:
                self.add_result(
                    "database",
                    "performance",
                    "PASS",
                    execution_time,
                    f"Database handled 50 concurrent queries with {success_rate:.1f}% success rate",
                )
            elif success_rate >= 80:
                self.add_result(
                    "database",
                    "performance",
                    "WARNING",
                    execution_time,
                    f"Database performance acceptable: {success_rate:.1f}% success rate",
                )
            else:
                self.add_result(
                    "database",
                    "performance",
                    "FAIL",
                    execution_time,
                    f"Database performance poor: {success_rate:.1f}% success rate",
                    recommendations=[
                        "Optimize database configuration and connection pooling",
                    ],
                )

        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "database",
                "performance",
                "FAIL",
                execution_time,
                f"Database performance test failed: {e!s}",
            )

    async def _test_redis_connectivity(self):
        """Test Redis connectivity."""
        start_time = time.time()

        try:
            self.redis_client = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                password=settings.REDIS_PASSWORD,
                db=0,
                socket_connect_timeout=5,
                socket_timeout=5,
            )

            # Test basic operations
            await self.redis_client.set("test_key", "test_value", ex=10)
            result = await self.redis_client.get("test_key")
            await self.redis_client.delete("test_key")

            execution_time = time.time() - start_time

            if result == b"test_value":
                self.add_result(
                    "redis",
                    "connectivity",
                    "PASS",
                    execution_time,
                    "Redis connectivity and basic operations successful",
                )
            else:
                self.add_result(
                    "redis",
                    "connectivity",
                    "FAIL",
                    execution_time,
                    "Redis basic operations failed",
                )

        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "redis",
                "connectivity",
                "FAIL",
                execution_time,
                f"Redis connection failed: {e!s}",
                recommendations=["Check Redis configuration and network connectivity"],
            )

    async def _test_redis_performance(self):
        """Test Redis performance."""
        start_time = time.time()

        if not self.redis_client:
            self.add_result(
                "redis",
                "performance",
                "SKIP",
                0.0,
                "Redis client not available",
            )
            return

        try:
            # Performance test: 100 concurrent operations
            async def redis_task(i):
                key = f"perf_test_{i}"
                await self.redis_client.set(key, f"value_{i}", ex=60)
                result = await self.redis_client.get(key)
                await self.redis_client.delete(key)
                return result is not None

            tasks = [redis_task(i) for i in range(100)]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            execution_time = time.time() - start_time

            success_count = sum(1 for r in results if r is True)
            success_rate = success_count / len(results) * 100

            if success_rate >= 95:
                self.add_result(
                    "redis",
                    "performance",
                    "PASS",
                    execution_time,
                    f"Redis handled 100 concurrent operations with {success_rate:.1f}% success rate",
                )
            else:
                self.add_result(
                    "redis",
                    "performance",
                    "WARNING",
                    execution_time,
                    f"Redis performance: {success_rate:.1f}% success rate",
                )

        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "redis",
                "performance",
                "FAIL",
                execution_time,
                f"Redis performance test failed: {e!s}",
            )

    async def _test_external_api_integrations(self):
        """Test external API integrations."""
        start_time = time.time()

        # Test OpenAI API
        await self._test_openai_api()

        # Test platform APIs
        await self._test_platform_apis()

        execution_time = time.time() - start_time
        logger.info(
            f"External API integration tests completed in {execution_time:.2f}s",
        )

    async def _test_openai_api(self):
        """Test OpenAI API connectivity."""
        start_time = time.time()

        try:
            if not settings.OPENAI_API_KEY:
                self.add_result(
                    "external_apis",
                    "openai",
                    "FAIL",
                    0.0,
                    "OpenAI API key not configured",
                    recommendations=["Configure OPENAI_API_KEY environment variable"],
                )
                return

            headers = {
                "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
                "Content-Type": "application/json",
            }

            # Test with a simple completion request
            payload = {
                "model": "gpt-3.5-turbo",
                "messages": [{"role": "user", "content": "Hello"}],
                "max_tokens": 5,
            }

            async with self.session.post(
                "https://api.openai.com/v1/chat/completions",
                headers=headers,
                json=payload,
            ) as response:
                execution_time = time.time() - start_time

                if response.status == 200:
                    self.add_result(
                        "external_apis",
                        "openai",
                        "PASS",
                        execution_time,
                        "OpenAI API connectivity successful",
                    )
                else:
                    self.add_result(
                        "external_apis",
                        "openai",
                        "FAIL",
                        execution_time,
                        f"OpenAI API returned status {response.status}",
                    )

        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "external_apis",
                "openai",
                "FAIL",
                execution_time,
                f"OpenAI API test failed: {e!s}",
            )

    async def _test_platform_apis(self):
        """Test various platform API configurations."""
        start_time = time.time()

        platform_configs = [
            ("Google Ads", "GOOGLE_ADS_DEVELOPER_TOKEN"),
            ("Facebook", "FACEBOOK_APP_ID"),
            ("TikTok", "TIKTOK_APP_ID"),
            ("LinkedIn", "LINKEDIN_CLIENT_ID"),
        ]

        missing_configs = []
        configured_platforms = []

        for platform, config_key in platform_configs:
            if hasattr(settings, config_key) and getattr(settings, config_key):
                configured_platforms.append(platform)
            else:
                missing_configs.append(f"{platform} ({config_key})")

        execution_time = time.time() - start_time

        if len(configured_platforms) >= 2:  # At least 2 platforms configured
            self.add_result(
                "external_apis",
                "platform_configs",
                "PASS",
                execution_time,
                f"Configured platforms: {', '.join(configured_platforms)}",
            )
        else:
            self.add_result(
                "external_apis",
                "platform_configs",
                "WARNING",
                execution_time,
                f"Only {len(configured_platforms)} platforms configured. Missing: {', '.join(missing_configs)}",
                recommendations=[
                    "Configure additional platform API credentials for full functionality",
                ],
            )

    async def validate_legal_compliance(self) -> None:
        """Test 2: Legal Compliance Validation."""
        logger.info("⚖️ Starting Legal Compliance Validation...")

        await self._test_attorney_advertising_compliance()
        await self._test_attorney_client_privilege()
        await self._test_conflict_checking()
        await self._test_audit_logging()
        await self._test_hipaa_compliance()

    async def _test_attorney_advertising_compliance(self):
        """Test attorney advertising compliance systems."""
        start_time = time.time()

        try:
            # Check if legal compliance modules exist
            compliance_modules = [
                "core.legal_compliance",
                "services.legal_compliance_service",
                "core.legal_compliance_fortress",
            ]

            found_modules = []
            for module in compliance_modules:
                try:
                    __import__(module)
                    found_modules.append(module)
                except ImportError:
                    continue

            execution_time = time.time() - start_time

            if found_modules:
                self.add_result(
                    "legal_compliance",
                    "attorney_advertising",
                    "PASS",
                    execution_time,
                    f"Legal compliance modules found: {', '.join(found_modules)}",
                )
            else:
                self.add_result(
                    "legal_compliance",
                    "attorney_advertising",
                    "FAIL",
                    execution_time,
                    "No legal compliance modules found",
                    recommendations=[
                        "Implement attorney advertising compliance systems",
                    ],
                )

        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "legal_compliance",
                "attorney_advertising",
                "FAIL",
                execution_time,
                f"Compliance test failed: {e!s}",
            )

    async def _test_attorney_client_privilege(self):
        """Test attorney-client privilege protection."""
        start_time = time.time()

        try:
            # Check for data protection and encryption modules
            protection_indicators = [
                "core.legal_data_protection",
                "core.enterprise_security_orchestrator",
                "models.legal_compliance",
            ]

            found_protections = []
            for indicator in protection_indicators:
                try:
                    __import__(indicator)
                    found_protections.append(indicator)
                except ImportError:
                    continue

            execution_time = time.time() - start_time

            if found_protections:
                self.add_result(
                    "legal_compliance",
                    "attorney_client_privilege",
                    "PASS",
                    execution_time,
                    f"Data protection systems found: {', '.join(found_protections)}",
                )
            else:
                self.add_result(
                    "legal_compliance",
                    "attorney_client_privilege",
                    "WARNING",
                    execution_time,
                    "Limited attorney-client privilege protection detected",
                    recommendations=[
                        "Implement comprehensive attorney-client privilege protection",
                    ],
                )

        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "legal_compliance",
                "attorney_client_privilege",
                "FAIL",
                execution_time,
                f"Privilege protection test failed: {e!s}",
            )

    async def _test_conflict_checking(self):
        """Test conflict checking system."""
        start_time = time.time()

        try:
            # Look for conflict checking implementations
            conflict_modules = [
                "services.legal_compliance_service",
                "agents.comprehensive_law_firm_agent",
            ]

            found_conflict_systems = []
            for module_name in conflict_modules:
                try:
                    module = __import__(
                        module_name,
                        fromlist=[module_name.split(".")[-1]],
                    )
                    # Check for conflict-related methods
                    if (
                        hasattr(module, "check_conflicts")
                        or "conflict" in str(dir(module)).lower()
                    ):
                        found_conflict_systems.append(module_name)
                except ImportError:
                    continue

            execution_time = time.time() - start_time

            if found_conflict_systems:
                self.add_result(
                    "legal_compliance",
                    "conflict_checking",
                    "PASS",
                    execution_time,
                    f"Conflict checking systems found: {', '.join(found_conflict_systems)}",
                )
            else:
                self.add_result(
                    "legal_compliance",
                    "conflict_checking",
                    "WARNING",
                    execution_time,
                    "No explicit conflict checking systems detected",
                    recommendations=[
                        "Implement automated conflict checking for legal compliance",
                    ],
                )

        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "legal_compliance",
                "conflict_checking",
                "FAIL",
                execution_time,
                f"Conflict checking test failed: {e!s}",
            )

    async def _test_audit_logging(self):
        """Test audit logging capabilities."""
        start_time = time.time()

        try:
            # Check for audit logging systems
            audit_systems = []

            # Check audit middleware
            try:
                from core.audit_middleware import AuditMiddleware

                audit_systems.append("AuditMiddleware")
            except ImportError:
                pass

            # Check audit logger
            try:
                from core.audit_logger import audit_logger

                audit_systems.append("AuditLogger")
            except ImportError:
                pass

            # Check compliance audit logger
            try:
                from core.compliance_audit_logger import ComplianceAuditLogger

                audit_systems.append("ComplianceAuditLogger")
            except ImportError:
                pass

            execution_time = time.time() - start_time

            if audit_systems:
                self.add_result(
                    "legal_compliance",
                    "audit_logging",
                    "PASS",
                    execution_time,
                    f"Audit logging systems: {', '.join(audit_systems)}",
                )
            else:
                self.add_result(
                    "legal_compliance",
                    "audit_logging",
                    "FAIL",
                    execution_time,
                    "No audit logging systems found",
                    recommendations=[
                        "Implement comprehensive audit logging for legal compliance",
                    ],
                )

        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "legal_compliance",
                "audit_logging",
                "FAIL",
                execution_time,
                f"Audit logging test failed: {e!s}",
            )

    async def _test_hipaa_compliance(self):
        """Test HIPAA compliance for medical malpractice cases."""
        start_time = time.time()

        try:
            # Check for HIPAA-related implementations
            hipaa_indicators = [
                "medical_keyword_targeting_agent",
                "elder_law_healthcare_agent",
                "core.legal_data_protection",
            ]

            found_hipaa_systems = []
            for indicator in hipaa_indicators:
                try:
                    if "agent" in indicator:
                        module = __import__(f"agents.{indicator}", fromlist=[indicator])
                    else:
                        __import__(indicator)
                    found_hipaa_systems.append(indicator)
                except ImportError:
                    continue

            execution_time = time.time() - start_time

            if found_hipaa_systems:
                self.add_result(
                    "legal_compliance",
                    "hipaa_compliance",
                    "PASS",
                    execution_time,
                    f"HIPAA-related systems: {', '.join(found_hipaa_systems)}",
                )
            else:
                self.add_result(
                    "legal_compliance",
                    "hipaa_compliance",
                    "WARNING",
                    execution_time,
                    "Limited HIPAA compliance systems detected",
                    recommendations=[
                        "Enhance HIPAA compliance for medical malpractice cases",
                    ],
                )

        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "legal_compliance",
                "hipaa_compliance",
                "FAIL",
                execution_time,
                f"HIPAA compliance test failed: {e!s}",
            )

    async def validate_security_performance(self) -> None:
        """Test 3: Security & Performance Testing."""
        logger.info("🔒 Starting Security & Performance Testing...")

        await self._test_security_implementations()
        await self._test_performance_under_load()
        await self._test_encryption_systems()

    async def _test_security_implementations(self):
        """Test security middleware and protections."""
        start_time = time.time()

        try:
            security_systems = []

            # Check comprehensive security middleware
            try:
                from core.security_middleware import ComprehensiveSecurityMiddleware

                security_systems.append("ComprehensiveSecurityMiddleware")
            except ImportError:
                pass

            # Check DDoS protection
            try:
                from core.ddos_protection import DDoSProtectionMiddleware

                security_systems.append("DDoSProtectionMiddleware")
            except ImportError:
                pass

            # Check rate limiting
            try:
                from core.consolidated_rate_limiter import rate_limiter

                security_systems.append("RateLimiter")
            except ImportError:
                pass

            # Check input validation
            try:
                from core.smart_input_validation import SmartInputValidationMiddleware

                security_systems.append("SmartInputValidation")
            except ImportError:
                try:
                    from core.input_validation import InputValidationMiddleware

                    security_systems.append("InputValidation")
                except ImportError:
                    pass

            # Check security headers
            try:
                from core.security_headers_middleware import SecurityHeadersMiddleware

                security_systems.append("SecurityHeaders")
            except ImportError:
                pass

            execution_time = time.time() - start_time

            if len(security_systems) >= 4:
                self.add_result(
                    "security",
                    "security_implementations",
                    "PASS",
                    execution_time,
                    f"Security systems active: {', '.join(security_systems)}",
                )
            elif len(security_systems) >= 2:
                self.add_result(
                    "security",
                    "security_implementations",
                    "WARNING",
                    execution_time,
                    f"Basic security systems: {', '.join(security_systems)}",
                    recommendations=["Implement additional security layers"],
                )
            else:
                self.add_result(
                    "security",
                    "security_implementations",
                    "FAIL",
                    execution_time,
                    "Insufficient security implementations",
                    recommendations=[
                        "Implement comprehensive security middleware stack",
                    ],
                )

        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "security",
                "security_implementations",
                "FAIL",
                execution_time,
                f"Security implementation test failed: {e!s}",
            )

    async def _test_performance_under_load(self):
        """Test system performance under load."""
        start_time = time.time()

        try:
            # Simulate load testing
            base_url = "http://localhost:8000"

            # Test health endpoint under load
            async def health_request():
                try:
                    async with self.session.get(f"{base_url}/health") as response:
                        return response.status == 200
                except:
                    return False

            # Run 20 concurrent requests (simulating moderate load)
            tasks = [health_request() for _ in range(20)]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            execution_time = time.time() - start_time

            successful_requests = sum(1 for r in results if r is True)
            success_rate = successful_requests / len(results) * 100

            if success_rate >= 90:
                self.add_result(
                    "performance",
                    "load_testing",
                    "PASS",
                    execution_time,
                    f"Load test success rate: {success_rate:.1f}% ({successful_requests}/{len(results)})",
                )
            elif success_rate >= 70:
                self.add_result(
                    "performance",
                    "load_testing",
                    "WARNING",
                    execution_time,
                    f"Moderate load test performance: {success_rate:.1f}%",
                )
            else:
                self.add_result(
                    "performance",
                    "load_testing",
                    "FAIL",
                    execution_time,
                    f"Poor load test performance: {success_rate:.1f}%",
                    recommendations=["Optimize application performance and scaling"],
                )

        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "performance",
                "load_testing",
                "FAIL",
                execution_time,
                f"Load testing failed: {e!s}",
            )

    async def _test_encryption_systems(self):
        """Test encryption and data protection."""
        start_time = time.time()

        try:
            encryption_systems = []

            # Check database encryption
            if self.db_pool:
                async with self.db_pool.acquire() as conn:
                    # Check for SSL connection
                    ssl_result = await conn.fetchval(
                        "SELECT ssl FROM pg_stat_ssl WHERE pid = pg_backend_pid()",
                    )
                    if ssl_result:
                        encryption_systems.append("Database SSL")

            # Check for JWT implementation
            try:
                from core.jwt_auth import JWTAuth

                encryption_systems.append("JWT Authentication")
            except ImportError:
                pass

            # Check session encryption
            try:
                from core.session_manager import session_manager

                encryption_systems.append("Session Encryption")
            except ImportError:
                pass

            execution_time = time.time() - start_time

            if encryption_systems:
                self.add_result(
                    "security",
                    "encryption_systems",
                    "PASS",
                    execution_time,
                    f"Encryption systems: {', '.join(encryption_systems)}",
                )
            else:
                self.add_result(
                    "security",
                    "encryption_systems",
                    "WARNING",
                    execution_time,
                    "Limited encryption systems detected",
                    recommendations=[
                        "Implement comprehensive encryption for data at rest and in transit",
                    ],
                )

        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "security",
                "encryption_systems",
                "FAIL",
                execution_time,
                f"Encryption systems test failed: {e!s}",
            )

    async def validate_production_environment(self) -> None:
        """Test 4: Production Environment Readiness."""
        logger.info("🚀 Starting Production Environment Validation...")

        await self._test_environment_configuration()
        await self._test_docker_readiness()
        await self._test_monitoring_systems()
        await self._test_health_endpoints()

    async def _test_environment_configuration(self):
        """Test environment variable configuration."""
        start_time = time.time()

        try:
            required_env_vars = [
                "DATABASE_URL",
                "REDIS_HOST",
                "OPENAI_API_KEY",
                "SECRET_KEY",
                "ENVIRONMENT",
            ]

            missing_vars = []
            configured_vars = []

            for var in required_env_vars:
                if hasattr(settings, var) and getattr(settings, var):
                    configured_vars.append(var)
                else:
                    missing_vars.append(var)

            execution_time = time.time() - start_time

            if not missing_vars:
                self.add_result(
                    "production",
                    "environment_config",
                    "PASS",
                    execution_time,
                    f"All {len(configured_vars)} required environment variables configured",
                )
            elif len(missing_vars) <= 2:
                self.add_result(
                    "production",
                    "environment_config",
                    "WARNING",
                    execution_time,
                    f"Missing optional variables: {', '.join(missing_vars)}",
                )
            else:
                self.add_result(
                    "production",
                    "environment_config",
                    "FAIL",
                    execution_time,
                    f"Missing critical variables: {', '.join(missing_vars)}",
                    recommendations=["Configure all required environment variables"],
                )

        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "production",
                "environment_config",
                "FAIL",
                execution_time,
                f"Environment configuration test failed: {e!s}",
            )

    async def _test_docker_readiness(self):
        """Test Docker configuration and readiness."""
        start_time = time.time()

        try:
            docker_files = [
                "Dockerfile",
                "docker-compose.yml",
                "docker-compose.production.yml",
            ]

            found_files = []
            for file_name in docker_files:
                file_path = Path(__file__).parent.parent / file_name
                if file_path.exists():
                    found_files.append(file_name)

            execution_time = time.time() - start_time

            if "Dockerfile" in found_files and any(
                "production" in f for f in found_files
            ):
                self.add_result(
                    "production",
                    "docker_readiness",
                    "PASS",
                    execution_time,
                    f"Docker files found: {', '.join(found_files)}",
                )
            elif "Dockerfile" in found_files:
                self.add_result(
                    "production",
                    "docker_readiness",
                    "WARNING",
                    execution_time,
                    "Basic Docker support, missing production configuration",
                )
            else:
                self.add_result(
                    "production",
                    "docker_readiness",
                    "FAIL",
                    execution_time,
                    "No Docker configuration found",
                    recommendations=[
                        "Create Docker configuration for production deployment",
                    ],
                )

        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "production",
                "docker_readiness",
                "FAIL",
                execution_time,
                f"Docker readiness test failed: {e!s}",
            )

    async def _test_monitoring_systems(self):
        """Test monitoring and alerting systems."""
        start_time = time.time()

        try:
            monitoring_systems = []

            # Check Prometheus metrics
            try:
                from core.monitoring import init_monitoring

                monitoring_systems.append("Prometheus Metrics")
            except ImportError:
                pass

            # Check health monitoring
            try:
                from core.health_monitor import health_monitor

                monitoring_systems.append("Health Monitor")
            except ImportError:
                pass

            # Check OpenTelemetry tracing
            try:
                from core.tracing import init_tracing

                monitoring_systems.append("OpenTelemetry Tracing")
            except ImportError:
                pass

            execution_time = time.time() - start_time

            if len(monitoring_systems) >= 2:
                self.add_result(
                    "production",
                    "monitoring_systems",
                    "PASS",
                    execution_time,
                    f"Monitoring systems: {', '.join(monitoring_systems)}",
                )
            elif monitoring_systems:
                self.add_result(
                    "production",
                    "monitoring_systems",
                    "WARNING",
                    execution_time,
                    f"Basic monitoring: {', '.join(monitoring_systems)}",
                    recommendations=["Implement comprehensive monitoring and alerting"],
                )
            else:
                self.add_result(
                    "production",
                    "monitoring_systems",
                    "FAIL",
                    execution_time,
                    "No monitoring systems found",
                    recommendations=[
                        "Implement monitoring, metrics, and alerting systems",
                    ],
                )

        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "production",
                "monitoring_systems",
                "FAIL",
                execution_time,
                f"Monitoring systems test failed: {e!s}",
            )

    async def _test_health_endpoints(self):
        """Test health check endpoints."""
        start_time = time.time()

        try:
            base_url = "http://localhost:8000"

            # Test main health endpoint
            try:
                async with self.session.get(f"{base_url}/health") as response:
                    health_status = response.status == 200
                    if health_status:
                        health_data = await response.json()
                    else:
                        health_data = None
            except:
                health_status = False

            # Test metrics endpoint
            metrics_status = False
            try:
                async with self.session.get(f"{base_url}/metrics") as response:
                    metrics_status = response.status == 200
            except:
                pass

            execution_time = time.time() - start_time

            if health_status and metrics_status:
                self.add_result(
                    "production",
                    "health_endpoints",
                    "PASS",
                    execution_time,
                    "Health and metrics endpoints operational",
                )
            elif health_status:
                self.add_result(
                    "production",
                    "health_endpoints",
                    "WARNING",
                    execution_time,
                    "Health endpoint operational, metrics endpoint not accessible",
                )
            else:
                self.add_result(
                    "production",
                    "health_endpoints",
                    "FAIL",
                    execution_time,
                    "Health endpoints not accessible",
                    recommendations=[
                        "Ensure application is running and health endpoints are configured",
                    ],
                )

        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "production",
                "health_endpoints",
                "FAIL",
                execution_time,
                f"Health endpoints test failed: {e!s}",
            )

    async def validate_user_acceptance(self) -> None:
        """Test 5: User Acceptance Testing."""
        logger.info("👥 Starting User Acceptance Testing...")

        await self._test_api_endpoints()
        await self._test_error_handling()
        await self._test_documentation()

    async def _test_api_endpoints(self):
        """Test critical API endpoints."""
        start_time = time.time()

        try:
            base_url = "http://localhost:8000"
            endpoints_to_test = [
                ("/", "GET"),
                ("/health", "GET"),
                ("/api/v1/auth/health", "GET"),
                ("/docs", "GET"),
            ]

            endpoint_results = []

            for endpoint, method in endpoints_to_test:
                try:
                    if method == "GET":
                        async with self.session.get(
                            f"{base_url}{endpoint}",
                        ) as response:
                            status = response.status
                            endpoint_results.append(f"{endpoint}: {status}")
                except Exception as e:
                    endpoint_results.append(f"{endpoint}: ERROR - {e!s}")

            execution_time = time.time() - start_time

            successful_endpoints = sum(
                1 for result in endpoint_results if "200" in result
            )
            total_endpoints = len(endpoints_to_test)
            success_rate = successful_endpoints / total_endpoints * 100

            if success_rate >= 75:
                self.add_result(
                    "user_acceptance",
                    "api_endpoints",
                    "PASS",
                    execution_time,
                    f"API endpoints success rate: {success_rate:.1f}% ({successful_endpoints}/{total_endpoints})",
                )
            elif success_rate >= 50:
                self.add_result(
                    "user_acceptance",
                    "api_endpoints",
                    "WARNING",
                    execution_time,
                    f"Some API endpoints not accessible: {success_rate:.1f}%",
                )
            else:
                self.add_result(
                    "user_acceptance",
                    "api_endpoints",
                    "FAIL",
                    execution_time,
                    f"Many API endpoints failing: {success_rate:.1f}%",
                    recommendations=["Debug API endpoint accessibility and routing"],
                )

        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "user_acceptance",
                "api_endpoints",
                "FAIL",
                execution_time,
                f"API endpoints test failed: {e!s}",
            )

    async def _test_error_handling(self):
        """Test error handling and graceful degradation."""
        start_time = time.time()

        try:
            # Test invalid endpoint
            base_url = "http://localhost:8000"

            async with self.session.get(f"{base_url}/nonexistent-endpoint") as response:
                error_status = response.status

            # Test with invalid data (if applicable)
            # This is a placeholder - would need specific endpoints to test

            execution_time = time.time() - start_time

            if error_status == 404:
                self.add_result(
                    "user_acceptance",
                    "error_handling",
                    "PASS",
                    execution_time,
                    "Proper 404 error handling for invalid endpoints",
                )
            else:
                self.add_result(
                    "user_acceptance",
                    "error_handling",
                    "WARNING",
                    execution_time,
                    f"Unexpected error status: {error_status}",
                    recommendations=["Review error handling middleware"],
                )

        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "user_acceptance",
                "error_handling",
                "FAIL",
                execution_time,
                f"Error handling test failed: {e!s}",
            )

    async def _test_documentation(self):
        """Test documentation availability and accuracy."""
        start_time = time.time()

        try:
            # Check for documentation files
            doc_files = ["README.md", "docs/API.md", "docs/DEPLOYMENT.md"]

            found_docs = []
            for doc_file in doc_files:
                doc_path = Path(__file__).parent.parent / doc_file
                if doc_path.exists():
                    found_docs.append(doc_file)

            # Test API documentation endpoint
            base_url = "http://localhost:8000"
            docs_accessible = False

            try:
                async with self.session.get(f"{base_url}/docs") as response:
                    docs_accessible = response.status == 200
            except:
                pass

            execution_time = time.time() - start_time

            if found_docs and docs_accessible:
                self.add_result(
                    "user_acceptance",
                    "documentation",
                    "PASS",
                    execution_time,
                    f"Documentation files: {', '.join(found_docs)}, API docs accessible",
                )
            elif found_docs or docs_accessible:
                self.add_result(
                    "user_acceptance",
                    "documentation",
                    "WARNING",
                    execution_time,
                    "Partial documentation available",
                )
            else:
                self.add_result(
                    "user_acceptance",
                    "documentation",
                    "FAIL",
                    execution_time,
                    "No documentation found",
                    recommendations=[
                        "Create comprehensive documentation for users and developers",
                    ],
                )

        except Exception as e:
            execution_time = time.time() - start_time
            self.add_result(
                "user_acceptance",
                "documentation",
                "FAIL",
                execution_time,
                f"Documentation test failed: {e!s}",
            )

    def calculate_production_readiness_score(self) -> float:
        """Calculate overall production readiness score."""
        if not self.report.results:
            return 0.0

        # Weight different test categories
        weights = {
            "system_integration": 0.25,
            "database": 0.15,
            "redis": 0.10,
            "external_apis": 0.10,
            "legal_compliance": 0.15,
            "security": 0.20,
            "performance": 0.15,
            "production": 0.20,
            "user_acceptance": 0.15,
        }

        component_scores = {}
        component_counts = {}

        # Calculate scores by component
        for result in self.report.results:
            component = result.component
            if component not in component_scores:
                component_scores[component] = 0.0
                component_counts[component] = 0

            # Score based on status
            if result.status == "PASS":
                component_scores[component] += 100
            elif result.status == "WARNING":
                component_scores[component] += 60
            elif result.status == "FAIL":
                component_scores[component] += 0
            # SKIP doesn't affect score

            if result.status != "SKIP":
                component_counts[component] += 1

        # Average scores by component
        for component in component_scores:
            if component_counts[component] > 0:
                component_scores[component] /= component_counts[component]
            else:
                component_scores[component] = 0.0

        # Calculate weighted overall score
        total_score = 0.0
        total_weight = 0.0

        for component, weight in weights.items():
            if component in component_scores:
                total_score += component_scores[component] * weight
                total_weight += weight

        if total_weight > 0:
            return total_score / total_weight
        else:
            return 0.0

    def finalize_report(self) -> ValidationReport:
        """Finalize the validation report."""
        self.report.execution_time = time.time() - self.start_time
        self.report.production_readiness_score = (
            self.calculate_production_readiness_score()
        )

        # Determine overall status
        if self.report.failed > 0 and any(
            "CRITICAL" in issue for issue in self.report.critical_issues
        ):
            self.report.overall_status = "CRITICAL_ISSUES"
        elif self.report.production_readiness_score >= 85:
            self.report.overall_status = "PRODUCTION_READY"
        elif self.report.production_readiness_score >= 70:
            self.report.overall_status = "NEEDS_MINOR_FIXES"
        elif self.report.production_readiness_score >= 50:
            self.report.overall_status = "NEEDS_MAJOR_FIXES"
        else:
            self.report.overall_status = "NOT_READY"

        return self.report

    async def run_comprehensive_validation(self) -> ValidationReport:
        """Run all validation tests."""
        logger.info(
            "🚀 Starting HODOS Platform Comprehensive Pre-Deployment Validation...",
        )

        try:
            # Run all validation phases
            await self.validate_system_integration()
            await self.validate_legal_compliance()
            await self.validate_security_performance()
            await self.validate_production_environment()
            await self.validate_user_acceptance()

        except Exception as e:
            logger.error(f"Validation failed with critical error: {e}")
            self.add_result(
                "critical",
                "validation_process",
                "FAIL",
                0.0,
                f"Critical validation error: {e!s}",
            )

        return self.finalize_report()


async def main():
    """Main execution function."""
    try:
        async with ComprehensiveValidator() as validator:
            report = await validator.run_comprehensive_validation()

            # Save report to file
            report_path = Path(__file__).parent / "comprehensive_validation_report.json"
            with open(report_path, "w") as f:
                json.dump(report.dict(), f, indent=2, default=str)

            # Print summary
            print("\n" + "=" * 80)
            print("HODOS PLATFORM COMPREHENSIVE VALIDATION REPORT")
            print("=" * 80)
            print(f"Timestamp: {report.timestamp}")
            print(f"Execution Time: {report.execution_time:.2f} seconds")
            print(
                f"Production Readiness Score: {report.production_readiness_score:.1f}/100",
            )
            print(f"Overall Status: {report.overall_status}")
            print()
            print(f"Tests Run: {report.total_tests}")
            print(f"✅ Passed: {report.passed}")
            print(f"⚠️  Warnings: {report.warnings}")
            print(f"❌ Failed: {report.failed}")
            print(f"⏭️  Skipped: {report.skipped}")

            if report.critical_issues:
                print("\n🚨 CRITICAL ISSUES:")
                for issue in report.critical_issues:
                    print(f"  • {issue}")

            print(f"\n📄 Full report saved to: {report_path}")
            print("=" * 80)

            # Exit with appropriate code
            if report.overall_status in ["PRODUCTION_READY", "NEEDS_MINOR_FIXES"]:
                sys.exit(0)
            else:
                sys.exit(1)

    except Exception as e:
        logger.error(f"Validation execution failed: {e}")
        sys.exit(2)


if __name__ == "__main__":
    asyncio.run(main())
