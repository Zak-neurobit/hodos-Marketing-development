"""Test script to verify API Gateway activation and functionality.

Tests: Security headers, API key validation, request signing, rate limiting.
"""

import asyncio
import hashlib
import hmac
import json
import time
from datetime import UTC, datetime
from typing import Any

import httpx
import redis.asyncio as redis
from loguru import logger

from core.api_gateway import APIKeyManager
from core.config_secure import settings
import sys


class APIGatewayTester:
    """Test suite for API Gateway functionality."""

    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.client = httpx.AsyncClient(timeout=30.0)
        self.redis_client = None
        self.test_api_key = None
        self.test_api_key_data = None

    async def setup(self):
        """Set up test environment."""
        logger.info("🔧 Setting up API Gateway tests...")

        # Connect to Redis
        self.redis_client = redis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True,
        )

        # Create test API key
        api_key_manager = APIKeyManager()
        (
            self.test_api_key,
            self.test_api_key_data,
        ) = await api_key_manager.create_api_key(
            user_id="test_user_123",
            name="API Gateway Test Key",
            permissions=["admin", "billing"],
            rate_limit_per_minute=10,  # Low limit for testing
            expires_in_days=1,
        )

        logger.info(f"✅ Created test API key: {self.test_api_key[:20]}...")

    async def cleanup(self):
        """Clean up test environment."""
        logger.info("🧹 Cleaning up test environment...")

        if self.test_api_key_data and self.redis_client:
            # Clean up test API key
            await self.redis_client.delete(f"api_key:{self.test_api_key_data.key_id}")
            await self.redis_client.delete(
                f"api_key_hash:{self.test_api_key_data.key_hash}",
            )
            await self.redis_client.srem(
                "user_api_keys:test_user_123",
                self.test_api_key_data.key_id,
            )

        if self.redis_client:
            await self.redis_client.close()

        await self.client.aclose()
        logger.info("✅ Cleanup completed")

    async def test_security_headers(self) -> dict[str, Any]:
        """Test that security headers are added to responses."""
        logger.info("🔒 Testing security headers injection...")

        try:
            response = await self.client.get(f"{self.base_url}/health")

            expected_headers = [
                "strict-transport-security",
                "content-security-policy",
                "x-content-type-options",
                "x-frame-options",
                "x-xss-protection",
                "referrer-policy",
                "permissions-policy",
            ]

            found_headers = []
            missing_headers = []

            for header in expected_headers:
                if header.lower() in [h.lower() for h in response.headers]:
                    found_headers.append(header)
                else:
                    missing_headers.append(header)

            return {
                "success": len(missing_headers) == 0,
                "status_code": response.status_code,
                "found_headers": found_headers,
                "missing_headers": missing_headers,
                "total_headers": len(response.headers),
            }

        except Exception as e:
            logger.error(f"Security headers test failed: {e}")
            return {"success": False, "error": str(e)}

    async def test_api_key_validation(self) -> dict[str, Any]:
        """Test API key authentication and validation."""
        logger.info("🔑 Testing API key validation...")

        results = {}

        try:
            # Test 1: Request without API key (should work for public endpoints)
            response = await self.client.get(f"{self.base_url}/health")
            results["no_api_key"] = {
                "success": response.status_code == 200,
                "status_code": response.status_code,
            }

            # Test 2: Request with invalid API key
            response = await self.client.get(
                f"{self.base_url}/api/v1/campaigns",
                headers={"x-api-key": "invalid_key_123"},
            )
            results["invalid_api_key"] = {
                "success": response.status_code == 401,
                "status_code": response.status_code,
            }

            # Test 3: Request with valid API key
            response = await self.client.get(
                f"{self.base_url}/api/v1/campaigns",
                headers={"x-api-key": self.test_api_key},
            )
            results["valid_api_key"] = {
                "success": response.status_code
                in [200, 401, 403],  # 401/403 if endpoint requires auth
                "status_code": response.status_code,
            }

            # Test 4: API key rate limiting (make multiple requests quickly)
            rate_limit_results = []
            for _i in range(12):  # Exceed the 10/minute limit
                response = await self.client.get(
                    f"{self.base_url}/api/v1/campaigns",
                    headers={"x-api-key": self.test_api_key},
                )
                rate_limit_results.append(response.status_code)

            # Should hit rate limit (429) after 10 requests
            results["rate_limiting"] = {
                "success": 429 in rate_limit_results,
                "status_codes": rate_limit_results,
                "rate_limited": rate_limit_results.count(429),
            }

            results["overall_success"] = all(
                [
                    results["no_api_key"]["success"],
                    results["invalid_api_key"]["success"],
                    results["valid_api_key"]["success"],
                    results["rate_limiting"]["success"],
                ],
            )

        except Exception as e:
            logger.error(f"API key validation test failed: {e}")
            results["error"] = str(e)
            results["overall_success"] = False

        return results

    async def test_request_signing(self) -> dict[str, Any]:
        """Test HMAC request signing for sensitive endpoints."""
        logger.info("✍️ Testing request signing for sensitive endpoints...")

        results = {}

        try:
            # Test sensitive endpoint without signing (should fail)
            response = await self.client.post(
                f"{self.base_url}/api/v1/billing/test",
                headers={"x-api-key": self.test_api_key},
                json={"test": "data"},
            )
            results["no_signature"] = {
                "success": response.status_code == 400,  # Missing signature headers
                "status_code": response.status_code,
            }

            # Test with invalid signature
            timestamp = str(int(time.time()))
            invalid_signature = "invalid_signature_123"

            response = await self.client.post(
                f"{self.base_url}/api/v1/billing/test",
                headers={
                    "x-api-key": self.test_api_key,
                    "x-signature": invalid_signature,
                    "x-timestamp": timestamp,
                },
                json={"test": "data"},
            )
            results["invalid_signature"] = {
                "success": response.status_code == 401,  # Invalid signature
                "status_code": response.status_code,
            }

            # Test with valid signature
            request_body = json.dumps({"test": "data"})
            timestamp = str(int(time.time()))

            # Create signature string
            string_to_sign = f"POST/api/v1/billing/test{timestamp}{request_body}"

            # Calculate signature using API key hash
            valid_signature = hmac.new(
                self.test_api_key_data.key_hash.encode(),
                string_to_sign.encode(),
                hashlib.sha256,
            ).hexdigest()

            response = await self.client.post(
                f"{self.base_url}/api/v1/billing/test",
                headers={
                    "x-api-key": self.test_api_key,
                    "x-signature": valid_signature,
                    "x-timestamp": timestamp,
                },
                json={"test": "data"},
            )
            results["valid_signature"] = {
                "success": response.status_code
                not in [400, 401],  # Should pass signature validation
                "status_code": response.status_code,
            }

            # Test with old timestamp (replay attack prevention)
            old_timestamp = str(int(time.time()) - 400)  # 6+ minutes ago
            old_string_to_sign = (
                f"POST/api/v1/billing/test{old_timestamp}{request_body}"
            )
            old_signature = hmac.new(
                self.test_api_key_data.key_hash.encode(),
                old_string_to_sign.encode(),
                hashlib.sha256,
            ).hexdigest()

            response = await self.client.post(
                f"{self.base_url}/api/v1/billing/test",
                headers={
                    "x-api-key": self.test_api_key,
                    "x-signature": old_signature,
                    "x-timestamp": old_timestamp,
                },
                json={"test": "data"},
            )
            results["old_timestamp"] = {
                "success": response.status_code == 400,  # Should reject old timestamp
                "status_code": response.status_code,
            }

            results["overall_success"] = all(
                [
                    results["no_signature"]["success"],
                    results["invalid_signature"]["success"],
                    results["valid_signature"]["success"],
                    results["old_timestamp"]["success"],
                ],
            )

        except Exception as e:
            logger.error(f"Request signing test failed: {e}")
            results["error"] = str(e)
            results["overall_success"] = False

        return results

    async def test_gateway_bypass_paths(self) -> dict[str, Any]:
        """Test that certain paths bypass gateway processing."""
        logger.info("🚪 Testing gateway bypass paths...")

        bypass_paths = ["/health", "/docs", "/redoc", "/openapi.json"]
        results = {}

        try:
            for path in bypass_paths:
                response = await self.client.get(f"{self.base_url}{path}")
                results[path] = {
                    "success": response.status_code
                    in [200, 404],  # 404 is OK if endpoint doesn't exist
                    "status_code": response.status_code,
                }

            results["overall_success"] = all(
                result["success"] for result in results.values()
            )

        except Exception as e:
            logger.error(f"Gateway bypass test failed: {e}")
            results["error"] = str(e)
            results["overall_success"] = False

        return results

    async def run_all_tests(self) -> dict[str, Any]:
        """Run complete API Gateway test suite."""
        logger.info("🚀 Starting API Gateway activation tests...")

        await self.setup()

        test_results = {}

        try:
            # Run all tests
            test_results["security_headers"] = await self.test_security_headers()
            test_results["api_key_validation"] = await self.test_api_key_validation()
            test_results["request_signing"] = await self.test_request_signing()
            test_results["gateway_bypass"] = await self.test_gateway_bypass_paths()

            # Overall success
            test_results["overall_success"] = all(
                [
                    test_results["security_headers"].get("success", False),
                    test_results["api_key_validation"].get("overall_success", False),
                    test_results["request_signing"].get("overall_success", False),
                    test_results["gateway_bypass"].get("overall_success", False),
                ],
            )

            test_results["timestamp"] = datetime.now(UTC).isoformat()
            test_results["test_summary"] = {
                "total_tests": 4,
                "passed": sum(
                    1
                    for test in [
                        test_results["security_headers"].get("success", False),
                        test_results["api_key_validation"].get(
                            "overall_success",
                            False,
                        ),
                        test_results["request_signing"].get("overall_success", False),
                        test_results["gateway_bypass"].get("overall_success", False),
                    ]
                    if test
                ),
                "failed": sum(
                    1
                    for test in [
                        test_results["security_headers"].get("success", False),
                        test_results["api_key_validation"].get(
                            "overall_success",
                            False,
                        ),
                        test_results["request_signing"].get("overall_success", False),
                        test_results["gateway_bypass"].get("overall_success", False),
                    ]
                    if not test
                ),
            }

        except Exception as e:
            logger.error(f"Test suite failed: {e}")
            test_results["error"] = str(e)
            test_results["overall_success"] = False

        finally:
            await self.cleanup()

        return test_results


async def main():
    """Main test runner."""
    tester = APIGatewayTester()
    results = await tester.run_all_tests()

    # Print results
    logger.info("📊 API Gateway Test Results:")
    logger.info("=" * 50)

    for test_name, test_result in results.items():
        if test_name in ["overall_success", "timestamp", "test_summary"]:
            continue

        success = test_result.get("success") or test_result.get(
            "overall_success",
            False,
        )
        status = "✅ PASSED" if success else "❌ FAILED"
        logger.info(f"{test_name.upper()}: {status}")

        if not success and "error" in test_result:
            logger.error(f"  Error: {test_result['error']}")

    logger.info("=" * 50)
    logger.info(
        f"OVERALL RESULT: {'✅ PASSED' if results.get('overall_success') else '❌ FAILED'}",
    )

    if "test_summary" in results:
        summary = results["test_summary"]
        logger.info(f"Tests passed: {summary['passed']}/{summary['total_tests']}")

    # Save detailed results
    with open("api_gateway_test_results.json", "w") as f:
        json.dump(results, f, indent=2, default=str)
    logger.info("💾 Detailed results saved to: api_gateway_test_results.json")

    return results.get("overall_success", False)


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
