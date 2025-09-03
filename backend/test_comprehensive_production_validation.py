#!/usr/bin/env python3
"""COMPREHENSIVE PRODUCTION VALIDATION TESTING FRAMEWORK.

This script executes end-to-end production testing to validate all HODOS systems
work correctly in the production environment before client onboarding.

Test Categories:
1. End-to-End User Journey Testing
2. Load & Performance Testing
3. Security & Compliance Testing
4. Business Process Testing
5. Integration Testing
6. Legal Industry Specific Testing
"""

import asyncio
import json
import logging
import os
import sys
import time
import traceback
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any, Optional

import aiohttp

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("production_validation.log"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger(__name__)


@dataclass
class TestResult:
    """Test result data structure."""

    category: str
    test_name: str
    status: str  # PASS, FAIL, SKIP, ERROR
    duration: float
    details: dict[str, Any]
    error_message: str | None = None
    remediation_steps: list[str] | None = None

    def __post_init__(self) -> None:
        """Initialize remediation steps if None."""
        if self.remediation_steps is None:
            self.remediation_steps = []


class ProductionTestSuite:
    """Comprehensive production testing framework."""

    def __init__(self, base_url: str = "http://localhost:8000") -> None:
        """Initialize the test suite."""
        self.base_url = base_url
        self.results: list[TestResult] = []
        self.start_time = datetime.now()
        self.session: aiohttp.ClientSession | None = None

    async def __aenter__(self):
        """Async context manager entry."""
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self.session:
            await self.session.close()

    def log_result(self, result: TestResult) -> None:
        """Log and store test result."""
        self.results.append(result)
        status_emoji = {"PASS": "✅", "FAIL": "❌", "SKIP": "⏭️", "ERROR": "🚨"}
        logger.info(
            f"{status_emoji.get(result.status, '?')} {result.category} - "
            f"{result.test_name}: {result.status} ({result.duration:.2f}s)",
        )
        if result.error_message:
            logger.error(f"   Error: {result.error_message}")
        if result.remediation_steps:
            logger.info(f"   Remediation: {'; '.join(result.remediation_steps)}")

    async def test_api_endpoint(
        self,
        endpoint: str,
        method: str = "GET",
        data: dict | None = None,
        expected_status: int = 200,
    ) -> TestResult:
        """Generic API endpoint testing."""
        start_time = time.time()
        try:
            url = f"{self.base_url}{endpoint}"

            if method == "GET":
                async with self.session.get(url) as response:
                    status = response.status
                    content = await response.json()
            elif method == "POST":
                async with self.session.post(url, json=data) as response:
                    status = response.status
                    content = await response.json()
            else:
                msg = f"Unsupported method: {method}"
                raise ValueError(msg)

            duration = time.time() - start_time

            if status == expected_status:
                return TestResult(
                    category="API",
                    test_name=f"{method} {endpoint}",
                    status="PASS",
                    duration=duration,
                    details={"status_code": status, "response": content},
                )
            else:
                return TestResult(
                    category="API",
                    test_name=f"{method} {endpoint}",
                    status="FAIL",
                    duration=duration,
                    details={"status_code": status, "expected": expected_status},
                    error_message=f"Expected status {expected_status}, got {status}",
                    remediation_steps=[
                        f"Check {endpoint} endpoint implementation",
                        "Verify request parameters",
                    ],
                )
        except Exception as e:
            duration = time.time() - start_time
            return TestResult(
                category="API",
                test_name=f"{method} {endpoint}",
                status="ERROR",
                duration=duration,
                details={},
                error_message=str(e),
                remediation_steps=[
                    "Check if server is running",
                    "Verify endpoint exists",
                    "Check network connectivity",
                ],
            )

    # ========== 1. END-TO-END USER JOURNEY TESTING ==========

    async def test_user_journey_law_firm_signup(self) -> list[TestResult]:
        """Test complete law firm signup and onboarding workflow."""
        results = []

        # Test user registration
        signup_data = {
            "email": f"test_firm_{uuid.uuid4()}@example.com",
            "password": "SecurePassword123!",
            "firm_name": "Test Law Firm",
            "practice_areas": ["Personal Injury", "Criminal Defense"],
            "jurisdiction": "California",
        }

        result = await self.test_api_endpoint(
            "/api/v1/auth/register",
            "POST",
            signup_data,
            201,
        )
        results.append(result)

        # Test login
        login_data = {
            "email": signup_data["email"],
            "password": signup_data["password"],
        }
        result = await self.test_api_endpoint(
            "/api/v1/auth/login",
            "POST",
            login_data,
            200,
        )
        results.append(result)

        # Test business profile creation
        profile_data = {
            "firm_name": "Test Law Firm",
            "address": "123 Legal St, Law City, CA 90210",
            "phone": "+1-555-LAWYER",
            "website": "https://testlawfirm.com",
            "practice_areas": ["Personal Injury", "Criminal Defense"],
            "target_clients": ["Auto Accident Victims", "DUI Defendants"],
        }

        result = await self.test_api_endpoint(
            "/api/v1/business-profile",
            "POST",
            profile_data,
            201,
        )
        results.append(result)

        return results

    async def test_marketing_campaign_creation(self) -> list[TestResult]:
        """Test marketing campaign creation and execution."""
        results = []

        # Test campaign creation
        campaign_data = {
            "name": "Personal Injury Lead Gen Campaign",
            "type": "google_ads",
            "budget": 5000.00,
            "target_audience": {
                "demographics": {"age_range": [25, 65], "location": ["California"]},
                "interests": ["legal services", "accident recovery"],
            },
            "ad_content": {
                "headline": "Injured? Get Expert Legal Help",
                "description": "Free consultation for accident victims. No fees unless we win.",
                "cta": "Call Now for Free Consultation",
            },
        }

        result = await self.test_api_endpoint(
            "/api/v1/campaigns",
            "POST",
            campaign_data,
            201,
        )
        results.append(result)

        # Test campaign optimization
        result = await self.test_api_endpoint(
            "/api/v1/optimization/campaigns/1",
            "POST",
            {"optimize": True},
            200,
        )
        results.append(result)

        return results

    async def test_legal_compliance_validation(self) -> list[TestResult]:
        """Test legal compliance for attorney advertising."""
        results = []

        # Test compliance check
        ad_content = {
            "headline": "Best Lawyer in Town - 100% Win Rate",
            "description": "We guarantee results. No other firm can match our success.",
            "jurisdiction": "California",
        }

        result = await self.test_api_endpoint(
            "/api/v1/legal/compliance/check",
            "POST",
            ad_content,
            200,
        )
        results.append(result)

        return results

    async def test_conflict_checking_system(self) -> list[TestResult]:
        """Test conflict checking with simulated client data."""
        results = []

        # Test conflict check
        client_data = {
            "name": "John Smith",
            "opposing_parties": ["ACME Insurance Corp"],
            "matter_type": "Personal Injury",
            "case_details": "Auto accident involving ACME insured driver",
        }

        result = await self.test_api_endpoint(
            "/api/v1/legal/conflicts/check",
            "POST",
            client_data,
            200,
        )
        results.append(result)

        return results

    async def test_revenue_tracking_analytics(self) -> list[TestResult]:
        """Test revenue tracking and analytics dashboard."""
        results = []

        # Test analytics dashboard
        result = await self.test_api_endpoint("/api/v1/analytics/revenue", "GET")
        results.append(result)

        # Test conversion tracking
        result = await self.test_api_endpoint(
            "/api/v1/conversion-tracking/summary",
            "GET",
        )
        results.append(result)

        return results

    # ========== 2. LOAD & PERFORMANCE TESTING ==========

    async def test_concurrent_users_load(
        self,
        concurrent_users: int = 150,
    ) -> list[TestResult]:
        """Test system under load with concurrent users."""
        results = []
        start_time = time.time()

        async def simulate_user_session() -> bool:
            """Simulate a single user session."""
            try:
                # Health check
                async with self.session.get(f"{self.base_url}/health") as response:
                    if response.status != 200:
                        return False

                # API calls
                endpoints = [
                    "/api/v1/campaigns",
                    "/api/v1/analytics/dashboard",
                    "/api/v1/platforms",
                ]
                for endpoint in endpoints:
                    async with self.session.get(
                        f"{self.base_url}{endpoint}",
                    ) as response:
                        if response.status >= 500:  # Server errors
                            return False

                return True
            except Exception:
                return False

        # Execute concurrent sessions
        tasks = [simulate_user_session() for _ in range(concurrent_users)]
        session_results = await asyncio.gather(*tasks, return_exceptions=True)

        duration = time.time() - start_time
        successful_sessions = sum(1 for result in session_results if result is True)
        failed_sessions = concurrent_users - successful_sessions

        if successful_sessions >= concurrent_users * 0.95:  # 95% success rate
            status = "PASS"
            error_message = None
            remediation = []
        else:
            status = "FAIL"
            error_message = f"{failed_sessions}/{concurrent_users} sessions failed"
            remediation = [
                "Increase server resources (CPU, memory)",
                "Optimize database queries",
                "Implement connection pooling",
                "Add caching layers",
            ]

        results.append(
            TestResult(
                category="Load Testing",
                test_name=f"Concurrent Users ({concurrent_users})",
                status=status,
                duration=duration,
                details={
                    "concurrent_users": concurrent_users,
                    "successful_sessions": successful_sessions,
                    "failed_sessions": failed_sessions,
                    "success_rate": successful_sessions / concurrent_users,
                },
                error_message=error_message,
                remediation_steps=remediation,
            ),
        )

        return results

    async def test_api_response_times(self) -> list[TestResult]:
        """Test API response times under load."""
        results = []

        critical_endpoints = [
            "/health",
            "/api/v1/campaigns",
            "/api/v1/analytics/dashboard",
            "/api/v1/agents/chat",
            "/api/v1/platforms",
        ]

        for endpoint in critical_endpoints:
            response_times = []
            for _ in range(10):  # 10 requests per endpoint
                start_time = time.time()
                try:
                    async with self.session.get(
                        f"{self.base_url}{endpoint}",
                    ):
                        duration = (time.time() - start_time) * 1000  # Convert to ms
                        response_times.append(duration)
                except Exception:
                    response_times.append(5000)  # 5 second timeout

            avg_response_time = sum(response_times) / len(response_times)
            max_response_time = max(response_times)

            if avg_response_time <= 200:  # 200ms threshold
                status = "PASS"
                error_message = None
                remediation = []
            else:
                status = "FAIL"
                error_message = (
                    f"Average response time {avg_response_time:.0f}ms "
                    "exceeds 200ms threshold"
                )
                remediation = [
                    "Optimize database queries",
                    "Add response caching",
                    "Review endpoint logic complexity",
                    "Consider CDN for static assets",
                ]

            results.append(
                TestResult(
                    category="Performance",
                    test_name=f"Response Time - {endpoint}",
                    status=status,
                    duration=max_response_time / 1000,  # Convert back to seconds
                    details={
                        "endpoint": endpoint,
                        "avg_response_time_ms": avg_response_time,
                        "max_response_time_ms": max_response_time,
                        "all_response_times_ms": response_times,
                    },
                    error_message=error_message,
                    remediation_steps=remediation,
                ),
            )

        return results

    # ========== 3. SECURITY & COMPLIANCE TESTING ==========

    async def test_security_headers(self) -> list[TestResult]:
        """Test security headers implementation."""
        results = []
        start_time = time.time()

        try:
            async with self.session.get(f"{self.base_url}/") as response:
                headers = response.headers

                required_headers = {
                    "X-Content-Type-Options": "nosniff",
                    "X-Frame-Options": "DENY",
                    "X-XSS-Protection": "1; mode=block",
                    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
                    "Content-Security-Policy": True,  # Just check presence
                }

                missing_headers = []
                for header, expected_value in required_headers.items():
                    if header not in headers:
                        missing_headers.append(header)
                    elif (
                        expected_value is not True and headers[header] != expected_value
                    ):
                        missing_headers.append(f"{header} (incorrect value)")

                duration = time.time() - start_time

                if not missing_headers:
                    results.append(
                        TestResult(
                            category="Security",
                            test_name="Security Headers",
                            status="PASS",
                            duration=duration,
                            details={"headers": dict(headers)},
                        ),
                    )
                else:
                    results.append(
                        TestResult(
                            category="Security",
                            test_name="Security Headers",
                            status="FAIL",
                            duration=duration,
                            details={
                                "headers": dict(headers),
                                "missing": missing_headers,
                            },
                            error_message=f"Missing or incorrect headers: {missing_headers}",
                            remediation_steps=[
                                "Enable security headers middleware",
                                "Configure proper CSP policy",
                                "Set HSTS for HTTPS enforcement",
                            ],
                        ),
                    )

        except Exception as e:
            duration = time.time() - start_time
            results.append(
                TestResult(
                    category="Security",
                    test_name="Security Headers",
                    status="ERROR",
                    duration=duration,
                    details={},
                    error_message=str(e),
                    remediation_steps=[
                        "Check server configuration",
                        "Verify security middleware",
                    ],
                ),
            )

        return results

    async def test_authentication_security(self) -> list[TestResult]:
        """Test authentication and authorization security."""
        results = []

        # Test unauthorized access
        protected_endpoints = [
            "/api/v1/campaigns",
            "/api/v1/analytics/dashboard",
            "/api/v1/business-profile",
        ]

        for endpoint in protected_endpoints:
            result = await self.test_api_endpoint(endpoint, "GET", expected_status=401)
            result.test_name = f"Auth Protection - {endpoint}"
            result.category = "Security"
            results.append(result)

        # Test SQL injection protection
        sql_injection_payloads = [
            "'; DROP TABLE users; --",
            "1' OR '1'='1",
            "admin'/**/OR/**/1=1#",
        ]

        for payload in sql_injection_payloads:
            login_data = {"email": payload, "password": "test"}
            result = await self.test_api_endpoint(
                "/api/v1/auth/login",
                "POST",
                login_data,
                400,
            )
            result.test_name = f"SQL Injection Protection - {payload[:20]}..."
            result.category = "Security"
            results.append(result)

        return results

    async def test_data_encryption(self) -> list[TestResult]:
        """Test data encryption and secure data handling."""
        results = []

        # Test HTTPS enforcement
        start_time = time.time()
        try:
            # This would normally test HTTPS redirect
            async with self.session.get(f"{self.base_url}/health") as response:
                duration = time.time() - start_time

                # Check if running on HTTPS in production
                is_secure = str(response.url).startswith("https://")

                results.append(
                    TestResult(
                        category="Security",
                        test_name="HTTPS Enforcement",
                        status=(
                            "PASS"
                            if is_secure or "localhost" in str(response.url)
                            else "FAIL"
                        ),
                        duration=duration,
                        details={"url": str(response.url), "secure": is_secure},
                        error_message=(
                            None
                            if is_secure or "localhost" in str(response.url)
                            else "Production should use HTTPS"
                        ),
                        remediation_steps=(
                            []
                            if is_secure
                            else [
                                "Configure SSL certificates",
                                "Enable HTTPS redirect",
                            ]
                        ),
                    ),
                )
        except Exception as e:
            duration = time.time() - start_time
            results.append(
                TestResult(
                    category="Security",
                    test_name="HTTPS Enforcement",
                    status="ERROR",
                    duration=duration,
                    details={},
                    error_message=str(e),
                    remediation_steps=["Check SSL configuration"],
                ),
            )

        return results

    # ========== 4. BUSINESS PROCESS TESTING ==========

    async def test_enterprise_sales_pipeline(self) -> list[TestResult]:
        """Test enterprise sales qualification and pipeline management."""
        results = []

        # Test lead qualification
        lead_data = {
            "company_name": "BigLaw Partners LLP",
            "contact_email": "managing.partner@biglawpartners.com",
            "firm_size": "50+ attorneys",
            "practice_areas": ["Corporate Law", "Litigation"],
            "marketing_budget": 100000,
            "current_challenges": ["Lead generation", "ROI tracking"],
        }

        result = await self.test_api_endpoint(
            "/api/v1/sales/leads",
            "POST",
            lead_data,
            201,
        )
        result.test_name = "Enterprise Lead Qualification"
        result.category = "Business Process"
        results.append(result)

        return results

    async def test_billing_payment_processing(self) -> list[TestResult]:
        """Test billing and payment processing systems."""
        results = []

        # Test billing calculation
        usage_data = {
            "workspace_id": "test_workspace",
            "usage_metrics": {
                "ai_agent_calls": 1000,
                "api_requests": 50000,
                "storage_gb": 10.5,
            },
            "billing_period": "2025-01",
        }

        result = await self.test_api_endpoint(
            "/api/v1/billing/calculate",
            "POST",
            usage_data,
            200,
        )
        result.test_name = "Billing Calculation"
        result.category = "Business Process"
        results.append(result)

        return results

    async def test_automated_onboarding(self) -> list[TestResult]:
        """Test automated customer onboarding workflows."""
        results = []

        # Test onboarding workflow
        onboarding_data = {
            "firm_id": "test_firm_123",
            "onboarding_steps": [
                "business_profile_setup",
                "first_campaign_creation",
                "analytics_dashboard_tour",
                "billing_setup",
            ],
        }

        result = await self.test_api_endpoint(
            "/api/v1/onboarding/start",
            "POST",
            onboarding_data,
            200,
        )
        result.test_name = "Automated Onboarding"
        result.category = "Business Process"
        results.append(result)

        return results

    # ========== 5. INTEGRATION TESTING ==========

    async def test_external_api_integrations(self) -> list[TestResult]:
        """Test all external API integrations."""
        results = []

        # Test platform integrations
        platforms = ["google_ads", "facebook_ads", "linkedin_ads", "youtube_ads"]

        for platform in platforms:
            result = await self.test_api_endpoint(
                f"/api/v1/platforms/{platform}/status",
                "GET",
            )
            result.test_name = f"{platform.title()} Integration"
            result.category = "Integration"
            results.append(result)

        return results

    async def test_webhook_notification_systems(self) -> list[TestResult]:
        """Test webhook and notification systems."""
        results = []

        # Test webhook registration
        webhook_data = {
            "url": "https://example.com/webhook",
            "events": ["campaign_completed", "lead_generated"],
            "secret": "webhook_secret_key",
        }

        result = await self.test_api_endpoint(
            "/api/v1/webhooks",
            "POST",
            webhook_data,
            201,
        )
        result.test_name = "Webhook Registration"
        result.category = "Integration"
        results.append(result)

        return results

    async def test_third_party_services(self) -> list[TestResult]:
        """Test third-party service integrations."""
        results = []

        # Test email service integration
        result = await self.test_api_endpoint(
            "/api/v1/integrations/email/status",
            "GET",
        )
        result.test_name = "Email Service Integration"
        result.category = "Integration"
        results.append(result)

        # Test analytics integration
        result = await self.test_api_endpoint(
            "/api/v1/integrations/analytics/status",
            "GET",
        )
        result.test_name = "Analytics Integration"
        result.category = "Integration"
        results.append(result)

        return results

    # ========== 6. LEGAL INDUSTRY SPECIFIC TESTING ==========

    async def test_attorney_advertising_compliance(self) -> list[TestResult]:
        """Test attorney advertising compliance across states."""
        results = []

        jurisdictions = ["California", "New York", "Florida", "Texas"]

        for jurisdiction in jurisdictions:
            ad_content = {
                "headline": "Experienced Personal Injury Attorney",
                "description": "Free consultation. Contingency fee basis.",
                "jurisdiction": jurisdiction,
            }

            result = await self.test_api_endpoint(
                "/api/v1/legal/advertising/compliance",
                "POST",
                ad_content,
                200,
            )
            result.test_name = f"Advertising Compliance - {jurisdiction}"
            result.category = "Legal Compliance"
            results.append(result)

        return results

    async def test_case_management_client_data(self) -> list[TestResult]:
        """Test case management and client data handling."""
        results = []

        # Test client data protection
        client_data = {
            "name": "Jane Doe",
            "case_type": "Personal Injury",
            "confidential_notes": "Attorney-client privileged information",
            "medical_records": "Sensitive medical data",
        }

        result = await self.test_api_endpoint(
            "/api/v1/legal/cases",
            "POST",
            client_data,
            201,
        )
        result.test_name = "Client Data Protection"
        result.category = "Legal Compliance"
        results.append(result)

        return results

    async def test_professional_liability_protection(self) -> list[TestResult]:
        """Test professional liability protection measures."""
        results = []

        # Test conflict checking
        result = await self.test_api_endpoint("/api/v1/legal/conflicts/check", "GET")
        result.test_name = "Professional Liability - Conflict Checking"
        result.category = "Legal Compliance"
        results.append(result)

        return results

    async def test_hipaa_compliance(self) -> list[TestResult]:
        """Test HIPAA compliance for medical malpractice scenarios."""
        results = []

        # Test HIPAA compliance validation
        medical_data = {
            "patient_info": "Encrypted patient data",
            "medical_records": "Protected health information",
            "case_type": "Medical Malpractice",
        }

        result = await self.test_api_endpoint(
            "/api/v1/legal/hipaa/validate",
            "POST",
            medical_data,
            200,
        )
        result.test_name = "HIPAA Compliance"
        result.category = "Legal Compliance"
        results.append(result)

        return results

    async def test_ethical_walls_information_barriers(self) -> list[TestResult]:
        """Test ethical wall and information barrier systems."""
        results = []

        # Test ethical wall enforcement
        conflict_data = {
            "attorney_id": "atty_001",
            "client_a": "ACME Corp",
            "client_b": "Competing Corp",
            "matter_type": "Corporate Litigation",
        }

        result = await self.test_api_endpoint(
            "/api/v1/legal/ethical-walls",
            "POST",
            conflict_data,
            200,
        )
        result.test_name = "Ethical Wall Enforcement"
        result.category = "Legal Compliance"
        results.append(result)

        return results

    # ========== TEST ORCHESTRATION ==========

    async def run_all_tests(self) -> dict[str, Any]:
        """Execute all production validation tests."""
        logger.info("🚀 Starting Comprehensive Production Validation Testing")
        logger.info("=" * 80)

        # Update todo status
        self.log_result(
            TestResult(
                category="Framework",
                test_name="Production Testing Framework Initialized",
                status="PASS",
                duration=0.0,
                details={
                    "base_url": self.base_url,
                    "start_time": self.start_time.isoformat(),
                },
            ),
        )

        test_suites = [
            (
                "1. End-to-End User Journey Testing",
                [
                    self.test_user_journey_law_firm_signup,
                    self.test_marketing_campaign_creation,
                    self.test_legal_compliance_validation,
                    self.test_conflict_checking_system,
                    self.test_revenue_tracking_analytics,
                ],
            ),
            (
                "2. Load & Performance Testing",
                [
                    self.test_concurrent_users_load,
                    self.test_api_response_times,
                ],
            ),
            (
                "3. Security & Compliance Testing",
                [
                    self.test_security_headers,
                    self.test_authentication_security,
                    self.test_data_encryption,
                ],
            ),
            (
                "4. Business Process Testing",
                [
                    self.test_enterprise_sales_pipeline,
                    self.test_billing_payment_processing,
                    self.test_automated_onboarding,
                ],
            ),
            (
                "5. Integration Testing",
                [
                    self.test_external_api_integrations,
                    self.test_webhook_notification_systems,
                    self.test_third_party_services,
                ],
            ),
            (
                "6. Legal Industry Specific Testing",
                [
                    self.test_attorney_advertising_compliance,
                    self.test_case_management_client_data,
                    self.test_professional_liability_protection,
                    self.test_hipaa_compliance,
                    self.test_ethical_walls_information_barriers,
                ],
            ),
        ]

        for suite_name, test_methods in test_suites:
            logger.info(f"\n📋 {suite_name}")
            logger.info("-" * len(suite_name))

            for test_method in test_methods:
                try:
                    test_results = await test_method()
                    for result in test_results:
                        self.log_result(result)
                except Exception as e:
                    error_result = TestResult(
                        category=suite_name.split(".")[1].strip(),
                        test_name=test_method.__name__,
                        status="ERROR",
                        duration=0.0,
                        details={},
                        error_message=str(e),
                        remediation_steps=[
                            f"Fix {test_method.__name__} implementation",
                            "Check test prerequisites",
                        ],
                    )
                    self.log_result(error_result)
                    logger.error(f"Test method {test_method.__name__} failed: {e}")
                    traceback.print_exc()

        return self.generate_comprehensive_report()

    def generate_comprehensive_report(self) -> dict[str, Any]:
        """Generate comprehensive test report with remediation steps."""
        end_time = datetime.now()
        duration = (end_time - self.start_time).total_seconds()

        # Calculate statistics
        total_tests = len(self.results)
        passed_tests = len([r for r in self.results if r.status == "PASS"])
        failed_tests = len([r for r in self.results if r.status == "FAIL"])
        error_tests = len([r for r in self.results if r.status == "ERROR"])
        skipped_tests = len([r for r in self.results if r.status == "SKIP"])

        # Group results by category
        by_category = {}
        for result in self.results:
            if result.category not in by_category:
                by_category[result.category] = []
            by_category[result.category].append(result)

        # Generate remediation plan
        remediation_plan = []
        critical_issues = []

        for result in self.results:
            if result.status in ["FAIL", "ERROR"] and result.remediation_steps:
                if (
                    "Security" in result.category
                    or "Legal Compliance" in result.category
                ):
                    critical_issues.extend(result.remediation_steps)
                remediation_plan.extend(result.remediation_steps)

        # Remove duplicates while preserving order
        remediation_plan = list(dict.fromkeys(remediation_plan))
        critical_issues = list(dict.fromkeys(critical_issues))

        report = {
            "test_summary": {
                "start_time": self.start_time.isoformat(),
                "end_time": end_time.isoformat(),
                "duration_seconds": duration,
                "total_tests": total_tests,
                "passed": passed_tests,
                "failed": failed_tests,
                "errors": error_tests,
                "skipped": skipped_tests,
                "success_rate": (passed_tests / total_tests * 100)
                if total_tests > 0
                else 0,
            },
            "results_by_category": {
                category: {
                    "total": len(results),
                    "passed": len([r for r in results if r.status == "PASS"]),
                    "failed": len([r for r in results if r.status == "FAIL"]),
                    "errors": len([r for r in results if r.status == "ERROR"]),
                    "tests": [asdict(r) for r in results],
                }
                for category, results in by_category.items()
            },
            "critical_issues": critical_issues,
            "remediation_plan": remediation_plan,
            "production_readiness": {
                "ready_for_deployment": (
                    passed_tests >= total_tests * 0.95 and len(critical_issues) == 0
                ),
                "confidence_score": (
                    (passed_tests / total_tests * 100) if total_tests > 0 else 0
                ),
                "blockers": critical_issues,
                "recommendations": (
                    remediation_plan[:10]
                    if len(remediation_plan) > 10
                    else remediation_plan
                ),
            },
        }

        return report


async def main() -> dict[str, Any]:
    """Main test execution function."""
    # Base URL for testing (can be configured for different environments)
    base_url = os.getenv("HODOS_API_URL", "http://localhost:8000")

    async with ProductionTestSuite(base_url) as test_suite:
        report = await test_suite.run_all_tests()

        # Save detailed report
        report_filename = f"production_validation_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_filename, "w") as f:
            json.dump(report, f, indent=2, default=str)

        # Print summary
        print("\n" + "=" * 80)
        print("🎯 PRODUCTION VALIDATION SUMMARY")
        print("=" * 80)

        summary = report["test_summary"]
        print(f"📊 Total Tests: {summary['total_tests']}")
        print(f"✅ Passed: {summary['passed']}")
        print(f"❌ Failed: {summary['failed']}")
        print(f"🚨 Errors: {summary['errors']}")
        print(f"📈 Success Rate: {summary['success_rate']:.1f}%")
        print(f"⏱️  Duration: {summary['duration_seconds']:.1f}s")

        readiness = report["production_readiness"]
        print(
            f"\n🚀 Production Ready: {'YES' if readiness['ready_for_deployment'] else 'NO'}",
        )
        print(f"🎯 Confidence Score: {readiness['confidence_score']:.1f}%")

        if readiness["blockers"]:
            print(f"\n🚨 CRITICAL BLOCKERS ({len(readiness['blockers'])}):")
            for i, blocker in enumerate(readiness["blockers"][:5], 1):
                print(f"   {i}. {blocker}")

        if readiness["recommendations"]:
            print(f"\n📝 TOP RECOMMENDATIONS ({len(readiness['recommendations'])}):")
            for i, rec in enumerate(readiness["recommendations"][:5], 1):
                print(f"   {i}. {rec}")

        print(f"\n📄 Detailed report saved: {report_filename}")
        print("=" * 80)

        return report


if __name__ == "__main__":
    try:
        report = asyncio.run(main())
        exit_code = 0 if report["production_readiness"]["ready_for_deployment"] else 1
        sys.exit(exit_code)
    except KeyboardInterrupt:
        logger.info("Test execution interrupted by user")
        sys.exit(130)
    except Exception as e:
        logger.error(f"Test execution failed: {e}")
        traceback.print_exc()
        sys.exit(1)
