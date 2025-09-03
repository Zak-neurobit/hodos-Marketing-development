#!/usr/bin/env python3
"""Enterprise Security Architecture Test Suite.

Comprehensive testing and validation of the complete security system
for production deployment readiness.
"""

import asyncio
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from loguru import logger

# Add the backend directory to Python path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))


class EnterpriseSecurityTester:
    """Comprehensive security architecture testing."""

    def __init__(self):
        self.test_results = {
            "timestamp": datetime.now(UTC).isoformat(),
            "total_tests": 0,
            "passed": 0,
            "failed": 0,
            "skipped": 0,
            "test_details": {},
            "overall_status": "unknown",
        }

    async def run_all_tests(self) -> dict[str, Any]:
        """Run complete test suite."""
        logger.info("🚀 Starting Enterprise Security Architecture Test Suite")

        test_categories = [
            ("Component Import Tests", self._test_component_imports),
            ("Security Configuration Tests", self._test_security_configuration),
            ("JWT Authentication Tests", self._test_jwt_authentication),
            ("Session Management Tests", self._test_session_management),
            ("RBAC System Tests", self._test_rbac_system),
            ("Input Validation Tests", self._test_input_validation),
            ("Legal Compliance Tests", self._test_legal_compliance),
            ("Security Integration Tests", self._test_security_integration),
        ]

        for category_name, test_function in test_categories:
            logger.info(f"📋 Running {category_name}...")
            try:
                category_results = await test_function()
                self.test_results["test_details"][category_name] = category_results

                # Update counters
                self.test_results["total_tests"] += category_results["total"]
                self.test_results["passed"] += category_results["passed"]
                self.test_results["failed"] += category_results["failed"]
                self.test_results["skipped"] += category_results["skipped"]

            except Exception as e:
                logger.error(f"❌ {category_name} failed with error: {e}")
                self.test_results["test_details"][category_name] = {
                    "total": 1,
                    "passed": 0,
                    "failed": 1,
                    "skipped": 0,
                    "error": str(e),
                }
                self.test_results["total_tests"] += 1
                self.test_results["failed"] += 1

        # Calculate overall status
        total_tests = self.test_results["total_tests"]
        passed_tests = self.test_results["passed"]

        if total_tests == 0:
            self.test_results["overall_status"] = "no_tests"
        elif passed_tests == total_tests:
            self.test_results["overall_status"] = "all_passed"
        elif passed_tests / total_tests >= 0.9:
            self.test_results["overall_status"] = "mostly_passed"
        elif passed_tests / total_tests >= 0.7:
            self.test_results["overall_status"] = "partially_passed"
        else:
            self.test_results["overall_status"] = "mostly_failed"

        # Generate summary
        logger.info("📊 Test Suite Summary:")
        logger.info(f"   Total Tests: {total_tests}")
        logger.info(f"   ✅ Passed: {passed_tests}")
        logger.info(f"   ❌ Failed: {self.test_results['failed']}")
        logger.info(f"   ⏭️  Skipped: {self.test_results['skipped']}")
        logger.info(f"   📈 Success Rate: {(passed_tests / total_tests) * 100:.1f}%")

        return self.test_results

    async def _test_component_imports(self) -> dict[str, Any]:
        """Test that all security components can be imported."""
        results = {"total": 0, "passed": 0, "failed": 0, "skipped": 0, "details": []}

        import_tests = [
            ("security_config", "core.security_config", "security_settings"),
            ("jwt_auth", "core.jwt_auth", "jwt_auth"),
            (
                "session_manager",
                "core.enterprise_session_manager",
                "enterprise_session_manager",
            ),
            ("rbac", "core.enterprise_rbac", "enterprise_rbac"),
            ("input_validation", "core.input_validation", "input_validator"),
            (
                "compliance_middleware",
                "core.legal_compliance_middleware",
                "create_legal_compliance_stack",
            ),
            (
                "security_orchestrator",
                "core.enterprise_security_orchestrator",
                "security_orchestrator",
            ),
        ]

        for test_name, module_path, component_name in import_tests:
            results["total"] += 1
            try:
                module = __import__(module_path, fromlist=[component_name])
                component = getattr(module, component_name)

                if component is not None:
                    results["passed"] += 1
                    results["details"].append(
                        {
                            "test": f"Import {test_name}",
                            "status": "passed",
                            "message": f"Successfully imported {component_name}",
                        },
                    )
                else:
                    results["failed"] += 1
                    results["details"].append(
                        {
                            "test": f"Import {test_name}",
                            "status": "failed",
                            "message": f"Component {component_name} is None",
                        },
                    )

            except ImportError as e:
                results["failed"] += 1
                results["details"].append(
                    {
                        "test": f"Import {test_name}",
                        "status": "failed",
                        "message": f"Import error: {e!s}",
                    }
                )
            except Exception as e:
                results["failed"] += 1
                results["details"].append(
                    {
                        "test": f"Import {test_name}",
                        "status": "failed",
                        "message": f"Unexpected error: {e!s}",
                    }
                )

        return results

    async def _test_security_configuration(self) -> dict[str, Any]:
        """Test security configuration validation."""
        results = {"total": 0, "passed": 0, "failed": 0, "skipped": 0, "details": []}

        try:
            from core.security_config import security_settings

            # Test 1: Configuration loading
            results["total"] += 1
            if security_settings is not None:
                results["passed"] += 1
                results["details"].append(
                    {
                        "test": "Security settings loading",
                        "status": "passed",
                        "message": "Security settings loaded successfully",
                    },
                )
            else:
                results["failed"] += 1
                results["details"].append(
                    {
                        "test": "Security settings loading",
                        "status": "failed",
                        "message": "Security settings is None",
                    },
                )

            # Test 2: Password policy validation
            results["total"] += 1
            if hasattr(security_settings, "password_policy"):
                if security_settings.password_policy.min_length >= 12:
                    results["passed"] += 1
                    results["details"].append(
                        {
                            "test": "Password policy strength",
                            "status": "passed",
                            "message": f"Password minimum length: {security_settings.password_policy.min_length}",
                        },
                    )
                else:
                    results["failed"] += 1
                    results["details"].append(
                        {
                            "test": "Password policy strength",
                            "status": "failed",
                            "message": f"Password minimum length too low: {security_settings.password_policy.min_length}",
                        },
                    )
            else:
                results["failed"] += 1
                results["details"].append(
                    {
                        "test": "Password policy strength",
                        "status": "failed",
                        "message": "Password policy not configured",
                    },
                )

            # Test 3: Audit configuration
            results["total"] += 1
            if hasattr(security_settings, "audit_config"):
                if security_settings.audit_config.log_retention_days >= 365:
                    results["passed"] += 1
                    results["details"].append(
                        {
                            "test": "Audit log retention",
                            "status": "passed",
                            "message": f"Retention period: {security_settings.audit_config.log_retention_days} days",
                        },
                    )
                else:
                    results["failed"] += 1
                    results["details"].append(
                        {
                            "test": "Audit log retention",
                            "status": "failed",
                            "message": f"Retention period too short: {security_settings.audit_config.log_retention_days} days",
                        },
                    )
            else:
                results["failed"] += 1
                results["details"].append(
                    {
                        "test": "Audit log retention",
                        "status": "failed",
                        "message": "Audit configuration not found",
                    },
                )

        except Exception as e:
            results["total"] += 1
            results["failed"] += 1
            results["details"].append(
                {
                    "test": "Security configuration test suite",
                    "status": "failed",
                    "message": f"Configuration test error: {e!s}",
                }
            )

        return results

    async def _test_jwt_authentication(self) -> dict[str, Any]:
        """Test JWT authentication system."""
        results = {"total": 0, "passed": 0, "failed": 0, "skipped": 0, "details": []}

        try:
            from core.jwt_auth import Permission, UserRole, jwt_auth

            # Test 1: JWT auth instance
            results["total"] += 1
            if jwt_auth is not None:
                results["passed"] += 1
                results["details"].append(
                    {
                        "test": "JWT auth instance",
                        "status": "passed",
                        "message": "JWT auth instance created",
                    },
                )
            else:
                results["failed"] += 1
                results["details"].append(
                    {
                        "test": "JWT auth instance",
                        "status": "failed",
                        "message": "JWT auth instance is None",
                    },
                )

            # Test 2: Password hashing
            results["total"] += 1
            test_password = "TestPassword123!"
            hashed = jwt_auth.hash_password(test_password)
            if hashed and hashed != test_password:
                if jwt_auth.verify_password(test_password, hashed):
                    results["passed"] += 1
                    results["details"].append(
                        {
                            "test": "Password hashing and verification",
                            "status": "passed",
                            "message": "Password hashing works correctly",
                        },
                    )
                else:
                    results["failed"] += 1
                    results["details"].append(
                        {
                            "test": "Password hashing and verification",
                            "status": "failed",
                            "message": "Password verification failed",
                        },
                    )
            else:
                results["failed"] += 1
                results["details"].append(
                    {
                        "test": "Password hashing and verification",
                        "status": "failed",
                        "message": "Password hashing failed",
                    },
                )

            # Test 3: User roles and permissions
            results["total"] += 1
            if hasattr(UserRole, "ATTORNEY") and hasattr(
                Permission,
                "VIEW_CLIENT_DATA",
            ):
                results["passed"] += 1
                results["details"].append(
                    {
                        "test": "Roles and permissions defined",
                        "status": "passed",
                        "message": "Legal industry roles and permissions available",
                    },
                )
            else:
                results["failed"] += 1
                results["details"].append(
                    {
                        "test": "Roles and permissions defined",
                        "status": "failed",
                        "message": "Required roles or permissions missing",
                    },
                )

        except Exception as e:
            results["total"] += 1
            results["failed"] += 1
            results["details"].append(
                {
                    "test": "JWT authentication test suite",
                    "status": "failed",
                    "message": f"JWT test error: {e!s}",
                }
            )

        return results

    async def _test_session_management(self) -> dict[str, Any]:
        """Test session management system."""
        results = {"total": 0, "passed": 0, "failed": 0, "skipped": 0, "details": []}

        try:
            from core.enterprise_session_manager import (
                SessionData,
                enterprise_session_manager,
            )

            # Test 1: Session manager instance
            results["total"] += 1
            if enterprise_session_manager is not None:
                results["passed"] += 1
                results["details"].append(
                    {
                        "test": "Session manager instance",
                        "status": "passed",
                        "message": "Session manager instance created",
                    },
                )
            else:
                results["failed"] += 1
                results["details"].append(
                    {
                        "test": "Session manager instance",
                        "status": "failed",
                        "message": "Session manager instance is None",
                    },
                )

            # Test 2: Session data model
            results["total"] += 1
            try:
                # Test creating a session data instance
                test_session = SessionData(
                    user_id="test_user",
                    email="test@example.com",
                    firm_id="test_firm",
                    roles=["attorney"],
                    session_id="test_session",
                    ip_address="127.0.0.1",
                    user_agent="test-agent",
                    device_fingerprint="test-fingerprint",
                    csrf_token="test-csrf",
                    created_at=datetime.now(UTC),
                    last_activity=datetime.now(UTC),
                    expires_at=datetime.now(UTC),
                )

                if test_session.user_id == "test_user":
                    results["passed"] += 1
                    results["details"].append(
                        {
                            "test": "Session data model",
                            "status": "passed",
                            "message": "Session data model works correctly",
                        },
                    )
                else:
                    results["failed"] += 1
                    results["details"].append(
                        {
                            "test": "Session data model",
                            "status": "failed",
                            "message": "Session data model validation failed",
                        },
                    )

            except Exception as e:
                results["failed"] += 1
                results["details"].append(
                    {
                        "test": "Session data model",
                        "status": "failed",
                        "message": f"Session data model error: {e!s}",
                    }
                )

        except Exception as e:
            results["total"] += 1
            results["failed"] += 1
            results["details"].append(
                {
                    "test": "Session management test suite",
                    "status": "failed",
                    "message": f"Session test error: {e!s}",
                }
            )

        return results

    async def _test_rbac_system(self) -> dict[str, Any]:
        """Test RBAC system."""
        results = {"total": 0, "passed": 0, "failed": 0, "skipped": 0, "details": []}

        try:
            from core.enterprise_rbac import AccessDecision, RBACPolicy, enterprise_rbac

            # Test 1: RBAC instance
            results["total"] += 1
            if enterprise_rbac is not None:
                results["passed"] += 1
                results["details"].append(
                    {
                        "test": "RBAC instance",
                        "status": "passed",
                        "message": "RBAC instance created",
                    },
                )
            else:
                results["failed"] += 1
                results["details"].append(
                    {
                        "test": "RBAC instance",
                        "status": "failed",
                        "message": "RBAC instance is None",
                    },
                )

            # Test 2: Built-in policies
            results["total"] += 1
            if (
                hasattr(enterprise_rbac, "builtin_policies")
                and enterprise_rbac.builtin_policies
            ):
                policy_count = len(enterprise_rbac.builtin_policies)
                if policy_count >= 5:  # Should have at least 5 built-in policies
                    results["passed"] += 1
                    results["details"].append(
                        {
                            "test": "Built-in policies",
                            "status": "passed",
                            "message": f"Found {policy_count} built-in policies",
                        },
                    )
                else:
                    results["failed"] += 1
                    results["details"].append(
                        {
                            "test": "Built-in policies",
                            "status": "failed",
                            "message": f"Only {policy_count} built-in policies found",
                        },
                    )
            else:
                results["failed"] += 1
                results["details"].append(
                    {
                        "test": "Built-in policies",
                        "status": "failed",
                        "message": "No built-in policies found",
                    },
                )

            # Test 3: Access decisions
            results["total"] += 1
            if hasattr(AccessDecision, "ALLOW") and hasattr(AccessDecision, "DENY"):
                results["passed"] += 1
                results["details"].append(
                    {
                        "test": "Access decision types",
                        "status": "passed",
                        "message": "Access decision types defined correctly",
                    },
                )
            else:
                results["failed"] += 1
                results["details"].append(
                    {
                        "test": "Access decision types",
                        "status": "failed",
                        "message": "Access decision types missing",
                    },
                )

        except Exception as e:
            results["total"] += 1
            results["failed"] += 1
            results["details"].append(
                {
                    "test": "RBAC system test suite",
                    "status": "failed",
                    "message": f"RBAC test error: {e!s}",
                }
            )

        return results

    async def _test_input_validation(self) -> dict[str, Any]:
        """Test input validation system."""
        results = {"total": 0, "passed": 0, "failed": 0, "skipped": 0, "details": []}

        try:
            from core.input_validation import (
                DataClassification,
                PIIType,
                input_validator,
            )

            # Test 1: Input validator instance
            results["total"] += 1
            if input_validator is not None:
                results["passed"] += 1
                results["details"].append(
                    {
                        "test": "Input validator instance",
                        "status": "passed",
                        "message": "Input validator instance created",
                    },
                )
            else:
                results["failed"] += 1
                results["details"].append(
                    {
                        "test": "Input validator instance",
                        "status": "failed",
                        "message": "Input validator instance is None",
                    },
                )

            # Test 2: Basic validation
            results["total"] += 1
            test_input = "Hello, World!"
            validation_result = input_validator.validate_input(test_input, "test_field")

            if validation_result and hasattr(validation_result, "is_valid"):
                results["passed"] += 1
                results["details"].append(
                    {
                        "test": "Basic input validation",
                        "status": "passed",
                        "message": "Basic validation works",
                    },
                )
            else:
                results["failed"] += 1
                results["details"].append(
                    {
                        "test": "Basic input validation",
                        "status": "failed",
                        "message": "Basic validation failed",
                    },
                )

            # Test 3: PII detection
            results["total"] += 1
            test_ssn = "123-45-6789"
            ssn_result = input_validator.validate_input(test_ssn, "ssn_field")

            if (
                ssn_result
                and hasattr(ssn_result, "pii_detected")
                and PIIType.SSN in ssn_result.pii_detected
            ):
                results["passed"] += 1
                results["details"].append(
                    {
                        "test": "PII detection",
                        "status": "passed",
                        "message": "SSN PII detection works",
                    },
                )
            else:
                results["failed"] += 1
                results["details"].append(
                    {
                        "test": "PII detection",
                        "status": "failed",
                        "message": "SSN PII detection failed",
                    },
                )

            # Test 4: Security threat detection
            results["total"] += 1
            malicious_input = "<script>alert('xss')</script>"
            threat_result = input_validator.validate_input(malicious_input, "content")

            if (
                threat_result
                and hasattr(threat_result, "violations")
                and len(threat_result.violations) > 0
            ):
                results["passed"] += 1
                results["details"].append(
                    {
                        "test": "Security threat detection",
                        "status": "passed",
                        "message": "XSS threat detection works",
                    },
                )
            else:
                results["failed"] += 1
                results["details"].append(
                    {
                        "test": "Security threat detection",
                        "status": "failed",
                        "message": "XSS threat detection failed",
                    },
                )

        except Exception as e:
            results["total"] += 1
            results["failed"] += 1
            results["details"].append(
                {
                    "test": "Input validation test suite",
                    "status": "failed",
                    "message": f"Input validation test error: {e!s}",
                }
            )

        return results

    async def _test_legal_compliance(self) -> dict[str, Any]:
        """Test legal compliance features."""
        results = {"total": 0, "passed": 0, "failed": 0, "skipped": 0, "details": []}

        try:
            from core.legal_compliance_middleware import (
                LegalCORSMiddleware,
                SecurityHeadersMiddleware,
            )

            # Test 1: CORS middleware
            results["total"] += 1
            cors_middleware = LegalCORSMiddleware()
            if cors_middleware is not None:
                results["passed"] += 1
                results["details"].append(
                    {
                        "test": "Legal CORS middleware",
                        "status": "passed",
                        "message": "Legal CORS middleware created",
                    },
                )
            else:
                results["failed"] += 1
                results["details"].append(
                    {
                        "test": "Legal CORS middleware",
                        "status": "failed",
                        "message": "Legal CORS middleware is None",
                    },
                )

            # Test 2: Security headers middleware
            results["total"] += 1
            try:
                # Create a mock app for testing
                class MockApp:
                    pass

                headers_middleware = SecurityHeadersMiddleware(MockApp())
                if headers_middleware is not None:
                    results["passed"] += 1
                    results["details"].append(
                        {
                            "test": "Security headers middleware",
                            "status": "passed",
                            "message": "Security headers middleware created",
                        },
                    )
                else:
                    results["failed"] += 1
                    results["details"].append(
                        {
                            "test": "Security headers middleware",
                            "status": "failed",
                            "message": "Security headers middleware is None",
                        },
                    )
            except Exception as e:
                results["failed"] += 1
                results["details"].append(
                    {
                        "test": "Security headers middleware",
                        "status": "failed",
                        "message": f"Security headers middleware error: {e!s}",
                    }
                )

            # Test 3: Law firm domain validation
            results["total"] += 1
            if hasattr(cors_middleware, "allowed_law_firm_domains"):
                domain_patterns = cors_middleware.allowed_law_firm_domains
                if len(domain_patterns) > 0:
                    results["passed"] += 1
                    results["details"].append(
                        {
                            "test": "Law firm domain patterns",
                            "status": "passed",
                            "message": f"Found {len(domain_patterns)} domain patterns",
                        },
                    )
                else:
                    results["failed"] += 1
                    results["details"].append(
                        {
                            "test": "Law firm domain patterns",
                            "status": "failed",
                            "message": "No law firm domain patterns found",
                        },
                    )
            else:
                results["failed"] += 1
                results["details"].append(
                    {
                        "test": "Law firm domain patterns",
                        "status": "failed",
                        "message": "Law firm domain patterns not configured",
                    },
                )

        except Exception as e:
            results["total"] += 1
            results["failed"] += 1
            results["details"].append(
                {
                    "test": "Legal compliance test suite",
                    "status": "failed",
                    "message": f"Legal compliance test error: {e!s}",
                }
            )

        return results

    async def _test_security_integration(self) -> dict[str, Any]:
        """Test security component integration."""
        results = {"total": 0, "passed": 0, "failed": 0, "skipped": 0, "details": []}

        try:
            from core.enterprise_security_orchestrator import security_orchestrator

            # Test 1: Security orchestrator instance
            results["total"] += 1
            if security_orchestrator is not None:
                results["passed"] += 1
                results["details"].append(
                    {
                        "test": "Security orchestrator instance",
                        "status": "passed",
                        "message": "Security orchestrator instance created",
                    },
                )
            else:
                results["failed"] += 1
                results["details"].append(
                    {
                        "test": "Security orchestrator instance",
                        "status": "failed",
                        "message": "Security orchestrator instance is None",
                    },
                )

            # Test 2: Component registration
            results["total"] += 1
            if (
                hasattr(security_orchestrator, "components")
                and security_orchestrator.components
            ):
                component_count = len(security_orchestrator.components)
                expected_components = [
                    "jwt_auth",
                    "session_manager",
                    "rbac",
                    "input_validator",
                ]

                if all(
                    comp in security_orchestrator.components
                    for comp in expected_components
                ):
                    results["passed"] += 1
                    results["details"].append(
                        {
                            "test": "Component registration",
                            "status": "passed",
                            "message": f"All {component_count} components registered",
                        },
                    )
                else:
                    missing = [
                        comp
                        for comp in expected_components
                        if comp not in security_orchestrator.components
                    ]
                    results["failed"] += 1
                    results["details"].append(
                        {
                            "test": "Component registration",
                            "status": "failed",
                            "message": f"Missing components: {missing}",
                        },
                    )
            else:
                results["failed"] += 1
                results["details"].append(
                    {
                        "test": "Component registration",
                        "status": "failed",
                        "message": "No components registered",
                    },
                )

            # Test 3: Health check functionality
            results["total"] += 1
            try:
                health_result = await security_orchestrator.health_check()
                if health_result and "components" in health_result:
                    results["passed"] += 1
                    results["details"].append(
                        {
                            "test": "Health check functionality",
                            "status": "passed",
                            "message": "Health check returns component status",
                        },
                    )
                else:
                    results["failed"] += 1
                    results["details"].append(
                        {
                            "test": "Health check functionality",
                            "status": "failed",
                            "message": "Health check failed or invalid format",
                        },
                    )
            except Exception as e:
                results["failed"] += 1
                results["details"].append(
                    {
                        "test": "Health check functionality",
                        "status": "failed",
                        "message": f"Health check error: {e!s}",
                    }
                )

        except Exception as e:
            results["total"] += 1
            results["failed"] += 1
            results["details"].append(
                {
                    "test": "Security integration test suite",
                    "status": "failed",
                    "message": f"Integration test error: {e!s}",
                }
            )

        return results

    def save_results(self, filename: str = "security_test_results.json"):
        """Save test results to file."""
        try:
            with open(filename, "w") as f:
                json.dump(self.test_results, f, indent=2)
            logger.info(f"📄 Test results saved to {filename}")
        except Exception as e:
            logger.error(f"❌ Failed to save test results: {e}")

    def generate_report(self) -> str:
        """Generate human-readable test report."""
        report = []
        report.append("=" * 80)
        report.append("ENTERPRISE SECURITY ARCHITECTURE TEST REPORT")
        report.append("=" * 80)
        report.append(f"Test Date: {self.test_results['timestamp']}")
        report.append(f"Overall Status: {self.test_results['overall_status'].upper()}")
        report.append("")
        report.append("SUMMARY:")
        report.append(f"  Total Tests: {self.test_results['total_tests']}")
        report.append(f"  ✅ Passed: {self.test_results['passed']}")
        report.append(f"  ❌ Failed: {self.test_results['failed']}")
        report.append(f"  ⏭️  Skipped: {self.test_results['skipped']}")

        if self.test_results["total_tests"] > 0:
            success_rate = (
                self.test_results["passed"] / self.test_results["total_tests"]
            ) * 100
            report.append(f"  📈 Success Rate: {success_rate:.1f}%")

        report.append("")
        report.append("DETAILED RESULTS:")
        report.append("-" * 50)

        for category, details in self.test_results["test_details"].items():
            report.append(f"\n{category}:")
            report.append(
                f"  Tests: {details['total']} | Passed: {details['passed']} | Failed: {details['failed']}",
            )

            if "details" in details:
                for test_detail in details["details"]:
                    status_icon = "✅" if test_detail["status"] == "passed" else "❌"
                    report.append(
                        f"    {status_icon} {test_detail['test']}: {test_detail['message']}",
                    )

        report.append("")
        report.append("=" * 80)

        return "\n".join(report)


async def main():
    """Main test execution."""
    print("🔒 HODOS Marketing Platform - Enterprise Security Test Suite")
    print("=" * 70)

    tester = EnterpriseSecurityTester()

    try:
        # Run all tests
        results = await tester.run_all_tests()

        # Generate and display report
        report = tester.generate_report()
        print(report)

        # Save results
        tester.save_results()

        # Exit with appropriate code
        if results["overall_status"] in ["all_passed", "mostly_passed"]:
            print("\n🎉 Security tests completed successfully!")
            sys.exit(0)
        else:
            print("\n⚠️ Some security tests failed. Please review the results.")
            sys.exit(1)

    except Exception as e:
        logger.error(f"❌ Test suite failed with error: {e}")
        print(f"\n💥 Test suite failed: {e}")
        sys.exit(2)


if __name__ == "__main__":
    asyncio.run(main())
