"""Enterprise Security Orchestrator for Law Firm Marketing Platform.

Main orchestration class that initializes and coordinates all security components
for production-ready enterprise deployment.
"""

import asyncio
from datetime import UTC, datetime

from fastapi import FastAPI
from loguru import logger

from .enterprise_rbac import enterprise_rbac
from .enterprise_session_manager import enterprise_session_manager
from .input_validation import ValidationMiddleware, input_validator
from .jwt_auth import jwt_auth
from .legal_compliance_middleware import create_legal_compliance_stack
from .security_config import security_settings


class EnterpriseSecurityOrchestrator:
    """Orchestrates all enterprise security components."""

    def __init__(self):
        self._initialized = False
        self.components = {
            "jwt_auth": jwt_auth,
            "session_manager": enterprise_session_manager,
            "rbac": enterprise_rbac,
            "input_validator": input_validator,
        }
        self.initialization_results = {}

    async def initialize_all_security_components(self) -> dict[str, bool]:
        """Initialize all security components in correct order."""
        if self._initialized:
            return self.initialization_results

        logger.info("🔒 Initializing Enterprise Security Architecture...")

        start_time = datetime.now(UTC)

        # Initialize components in dependency order
        initialization_tasks = [
            ("jwt_auth", self._initialize_jwt_auth()),
            ("session_manager", self._initialize_session_manager()),
            ("rbac", self._initialize_rbac()),
            ("input_validator", self._initialize_input_validator()),
        ]

        # Run initializations with timeout
        results = {}
        for component_name, task in initialization_tasks:
            try:
                logger.info(f"Initializing {component_name}...")
                success = await asyncio.wait_for(task, timeout=30.0)
                results[component_name] = success

                if success:
                    logger.info(f"✅ {component_name} initialized successfully")
                else:
                    logger.error(f"❌ {component_name} initialization failed")

            except asyncio.TimeoutError:
                logger.error(f"❌ {component_name} initialization timed out")
                results[component_name] = False

            except Exception as e:
                logger.error(f"❌ {component_name} initialization error: {e}")
                results[component_name] = False

        self.initialization_results = results

        # Validate overall security posture
        security_score = self._calculate_security_score(results)

        end_time = datetime.now(UTC)
        duration = (end_time - start_time).total_seconds()

        if all(results.values()):
            logger.info(
                f"🎉 Enterprise Security Architecture fully initialized! "
                f"Duration: {duration:.2f}s, Security Score: {security_score}/100",
            )
            self._initialized = True
        else:
            failed_components = [k for k, v in results.items() if not v]
            logger.error(
                f"⚠️ Security initialization partially failed. "
                f"Failed components: {failed_components}, "
                f"Security Score: {security_score}/100",
            )

        return results

    async def _initialize_jwt_auth(self) -> bool:
        """Initialize JWT authentication system."""
        try:
            await jwt_auth.initialize()
            return True
        except Exception as e:
            logger.error(f"JWT Auth initialization failed: {e}")
            return False

    async def _initialize_session_manager(self) -> bool:
        """Initialize enterprise session manager."""
        try:
            await enterprise_session_manager.initialize()
            return True
        except Exception as e:
            logger.error(f"Session Manager initialization failed: {e}")
            return False

    async def _initialize_rbac(self) -> bool:
        """Initialize RBAC system."""
        try:
            await enterprise_rbac.initialize()
            return True
        except Exception as e:
            logger.error(f"RBAC initialization failed: {e}")
            return False

    async def _initialize_input_validator(self) -> bool:
        """Initialize input validation system."""
        try:
            # Input validator is synchronous, just verify it's working
            test_result = input_validator.validate_input("test", "test_field")
            return test_result.is_valid
        except Exception as e:
            logger.error(f"Input Validator initialization failed: {e}")
            return False

    def _calculate_security_score(self, results: dict[str, bool]) -> int:
        """Calculate overall security score based on initialized components."""
        component_weights = {
            "jwt_auth": 30,  # Critical for authentication
            "session_manager": 25,  # Critical for session security
            "rbac": 25,  # Critical for authorization
            "input_validator": 20,  # Important for data validation
        }

        score = 0
        for component, success in results.items():
            if success:
                score += component_weights.get(component, 0)

        return score

    def configure_application_security(self, app: FastAPI) -> FastAPI:
        """Configure FastAPI application with all security middleware."""
        logger.info("🛡️ Configuring FastAPI security middleware...")

        # 1. Input validation middleware (first, to sanitize all inputs)
        app.add_middleware(ValidationMiddleware)
        logger.info("✅ Input validation middleware configured")

        # 2. Legal compliance stack (CORS, security headers, etc.)
        app = create_legal_compliance_stack(app)
        logger.info("✅ Legal compliance middleware stack configured")

        # 3. Custom security middleware for additional protection
        app.middleware("http")(self._security_monitoring_middleware)
        logger.info("✅ Security monitoring middleware configured")

        logger.info("🎯 FastAPI security configuration complete")

        return app

    async def _security_monitoring_middleware(self, request, call_next):
        """Custom middleware for security monitoring and threat detection."""
        start_time = datetime.now(UTC)
        client_ip = request.client.host if request.client else "unknown"

        try:
            # Basic threat detection
            if self._detect_potential_threats(request):
                logger.warning(f"Potential security threat detected from {client_ip}")
                # In production, you might want to block or rate-limit

            # Process request
            response = await call_next(request)

            # Log security-relevant requests
            if self._is_security_relevant_endpoint(request.url.path):
                duration = (datetime.now(UTC) - start_time).total_seconds()
                logger.info(
                    f"Security endpoint accessed: {request.method} {request.url.path} "
                    f"from {client_ip} - {response.status_code} ({duration:.3f}s)",
                )

            return response

        except Exception as e:
            logger.error(f"Security monitoring middleware error: {e}")
            # Continue processing - don't block on monitoring errors
            return await call_next(request)

    def _detect_potential_threats(self, request) -> bool:
        """Basic threat detection logic."""
        # Check for suspicious patterns in URLs
        suspicious_patterns = [
            "../",
            "..\\",
            "%2e%2e",
            "admin/",
            "wp-admin/",
            ".env",
            "config",
            "passwd",
            "/etc/",
            "cmd",
            "eval",
            "exec",
        ]

        url_path = request.url.path.lower()
        query_string = str(request.query_params).lower()

        for pattern in suspicious_patterns:
            if pattern in url_path or pattern in query_string:
                return True

        # Check for suspicious headers
        user_agent = request.headers.get("user-agent", "").lower()
        suspicious_user_agents = [
            "sqlmap",
            "nikto",
            "burpsuite",
            "scanner",
            "crawler",
            "bot",
            "spider",
            "wget",
            "curl",
        ]

        return any(agent in user_agent for agent in suspicious_user_agents)

    def _is_security_relevant_endpoint(self, path: str) -> bool:
        """Check if endpoint is security-relevant and should be logged."""
        security_patterns = [
            "/api/v1/auth",
            "/api/v1/admin",
            "/api/v1/clients",
            "/api/v1/billing",
            "/api/v1/users",
            "/api/v1/security",
        ]

        return any(path.startswith(pattern) for pattern in security_patterns)

    async def validate_security_configuration(self) -> dict[str, any]:
        """Comprehensive security configuration validation."""
        logger.info("🔍 Validating security configuration...")

        validation_results = {
            "timestamp": datetime.now(UTC).isoformat(),
            "overall_status": "unknown",
            "security_score": 0,
            "component_status": {},
            "configuration_issues": [],
            "recommendations": [],
            "compliance_status": {},
        }

        try:
            # Check component initialization status
            if not self._initialized:
                await self.initialize_all_security_components()

            validation_results["component_status"] = self.initialization_results
            validation_results["security_score"] = self._calculate_security_score(
                self.initialization_results,
            )

            # Validate security settings
            config_issues = self._validate_security_settings()
            validation_results["configuration_issues"] = config_issues

            # Check compliance status
            compliance_status = self._check_compliance_status()
            validation_results["compliance_status"] = compliance_status

            # Generate recommendations
            recommendations = self._generate_security_recommendations(
                self.initialization_results,
                config_issues,
                compliance_status,
            )
            validation_results["recommendations"] = recommendations

            # Determine overall status
            if validation_results["security_score"] >= 90 and not config_issues:
                validation_results["overall_status"] = "excellent"
            elif validation_results["security_score"] >= 75:
                validation_results["overall_status"] = "good"
            elif validation_results["security_score"] >= 50:
                validation_results["overall_status"] = "acceptable"
            else:
                validation_results["overall_status"] = "needs_improvement"

            logger.info(
                f"🎯 Security validation complete: "
                f"{validation_results['overall_status'].upper()} "
                f"(Score: {validation_results['security_score']}/100)",
            )

        except Exception as e:
            logger.error(f"Security validation failed: {e}")
            validation_results["overall_status"] = "validation_failed"
            validation_results["configuration_issues"].append(
                f"Validation process failed: {e!s}"
            )

        return validation_results

    def _validate_security_settings(self) -> list[str]:
        """Validate security configuration settings."""
        issues = []

        # Check environment
        if security_settings.is_production:
            # Production-specific checks
            if len(security_settings.secret_key) < 64:
                issues.append("Production secret key should be at least 64 characters")

            if not security_settings.cors_origins:
                issues.append("CORS origins must be configured for production")

            if "*" in security_settings.cors_origins:
                issues.append("CORS should not allow all origins (*) in production")

            if "localhost" in security_settings.database_url:
                issues.append("Production should not use localhost database")

        # Check password policy
        if security_settings.password_policy.min_length < 12:
            issues.append("Minimum password length should be at least 12 characters")

        # Check session configuration
        if security_settings.session_config.access_token_expire_minutes > 120:
            issues.append(
                "Access token expiration should not exceed 2 hours for law firms",
            )

        # Check audit configuration
        if security_settings.audit_config.log_retention_days < 2555:  # 7 years
            issues.append("Legal industry requires minimum 7 years audit log retention")

        return issues

    def _check_compliance_status(self) -> dict[str, bool]:
        """Check compliance with various frameworks."""
        return {
            "attorney_client_privilege": security_settings.compliance_config.attorney_client_privilege_enforcement,
            "ethical_walls": security_settings.compliance_config.ethical_wall_enforcement,
            "gdpr_ready": security_settings.compliance_config.data_retention_years >= 7,
            "audit_logging": security_settings.audit_config.log_authentication,
            "data_encryption": security_settings.encryption_config.database_encryption_at_rest,
            "session_security": security_settings.session_config.enforce_ip_binding,
        }

    def _generate_security_recommendations(
        self,
        component_status: dict[str, bool],
        config_issues: list[str],
        compliance_status: dict[str, bool],
    ) -> list[str]:
        """Generate security improvement recommendations."""
        recommendations = []

        # Component-based recommendations
        failed_components = [k for k, v in component_status.items() if not v]
        if failed_components:
            recommendations.append(
                f"Fix failed security components: {', '.join(failed_components)}",
            )

        # Configuration recommendations
        if config_issues:
            recommendations.append("Address configuration issues listed above")

        # Compliance recommendations
        failed_compliance = [k for k, v in compliance_status.items() if not v]
        if failed_compliance:
            recommendations.append(
                f"Enable compliance features: {', '.join(failed_compliance)}",
            )

        # General recommendations for law firms
        if security_settings.is_production:
            recommendations.extend(
                [
                    "Implement regular security audits",
                    "Set up automated vulnerability scanning",
                    "Configure security monitoring and alerting",
                    "Establish incident response procedures",
                    "Review and update security policies quarterly",
                ],
            )

        return recommendations

    async def health_check(self) -> dict[str, any]:
        """Comprehensive health check of all security components."""
        health_status = {
            "timestamp": datetime.now(UTC).isoformat(),
            "overall_healthy": True,
            "components": {},
        }

        # Check each component
        for component_name, component in self.components.items():
            try:
                if hasattr(component, "_initialized") and component._initialized:
                    health_status["components"][component_name] = {
                        "status": "healthy",
                        "initialized": True,
                        "last_check": datetime.now(UTC).isoformat(),
                    }
                else:
                    health_status["components"][component_name] = {
                        "status": "not_initialized",
                        "initialized": False,
                        "last_check": datetime.now(UTC).isoformat(),
                    }
                    health_status["overall_healthy"] = False

            except Exception as e:
                health_status["components"][component_name] = {
                    "status": "error",
                    "error": str(e),
                    "initialized": False,
                    "last_check": datetime.now(UTC).isoformat(),
                }
                health_status["overall_healthy"] = False

        return health_status

    async def shutdown_all_security_components(self):
        """Gracefully shutdown all security components."""
        logger.info("🔒 Shutting down Enterprise Security Architecture...")

        shutdown_tasks = []
        for component_name, component in self.components.items():
            if hasattr(component, "close"):
                shutdown_tasks.append(
                    self._safe_shutdown_component(component_name, component),
                )

        # Wait for all shutdowns with timeout
        try:
            await asyncio.wait_for(asyncio.gather(*shutdown_tasks), timeout=30.0)
            logger.info("✅ All security components shut down successfully")
        except TimeoutError:
            logger.warning("⚠️ Some security components shutdown timed out")
        except Exception as e:
            logger.error(f"❌ Error during security components shutdown: {e}")

        self._initialized = False

    async def _safe_shutdown_component(self, component_name: str, component):
        """Safely shutdown a single security component."""
        try:
            await component.close()
            logger.info(f"✅ {component_name} shut down successfully")
        except Exception as e:
            logger.error(f"❌ Error shutting down {component_name}: {e}")


# Global security orchestrator instance
security_orchestrator = EnterpriseSecurityOrchestrator()
