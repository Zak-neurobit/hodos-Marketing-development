"""Test that security headers are actually being added to responses."""

import json

import httpx
from loguru import logger


def test_security_headers():
    """Test security headers on various endpoints."""
    base_url = "http://localhost:8000"

    endpoints = [
        "/health",
        "/api/v1/campaigns",
        "/api/v1/analytics/dashboard",
    ]

    results = {}

    with httpx.Client() as client:
        for endpoint in endpoints:
            try:
                response = client.get(f"{base_url}{endpoint}", timeout=5.0)

                # Check for security headers
                security_headers = {
                    "strict-transport-security": response.headers.get(
                        "strict-transport-security",
                    ),
                    "content-security-policy": response.headers.get(
                        "content-security-policy"
                    ),
                    "x-content-type-options": response.headers.get(
                        "x-content-type-options",
                    ),
                    "x-frame-options": response.headers.get("x-frame-options"),
                    "x-xss-protection": response.headers.get("x-xss-protection"),
                    "referrer-policy": response.headers.get("referrer-policy"),
                    "permissions-policy": response.headers.get("permissions-policy"),
                }

                # Count present headers
                present = sum(1 for v in security_headers.values() if v is not None)
                total = len(security_headers)

                results[endpoint] = {
                    "status_code": response.status_code,
                    "headers_present": present,
                    "headers_total": total,
                    "security_headers": security_headers,
                }

                logger.info(f"{endpoint}: {present}/{total} security headers present")

            except Exception as e:
                logger.error(f"{endpoint}: {e}")
                results[endpoint] = {"error": str(e)}

    # Print summary
    print("\n" + "=" * 60)
    print("SECURITY HEADERS TEST RESULTS")
    print("=" * 60)

    for endpoint, result in results.items():
        if "error" in result:
            print(f"❌ {endpoint}: {result['error']}")
        else:
            present = result["headers_present"]
            total = result["headers_total"]
            status = "✅" if present == total else "⚠️" if present > 0 else "❌"
            print(
                f"{status} {endpoint}: {present}/{total} headers (HTTP {result['status_code']})",
            )

            if present < total:
                missing = [
                    k for k, v in result["security_headers"].items() if v is None
                ]
                print(f"   Missing: {', '.join(missing)}")

    # Save detailed results
    with open("security_headers_test.json", "w") as f:
        json.dump(results, f, indent=2)

    print("\nDetailed results saved to: security_headers_test.json")

    # Return True if any endpoint has all headers
    return any(
        r.get("headers_present") == r.get("headers_total") for r in results.values()
    )


if __name__ == "__main__":
    success = test_security_headers()
    exit(0 if success else 1)
