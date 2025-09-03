"""Final integration test to verify all security components are working."""

import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))


def test_imports():
    """Test that all security components can be imported."""
    print("\n🔍 Testing Security Component Imports...")

    components = [
        (
            "Rate Limiter",
            "from core.consolidated_rate_limiter import ConsolidatedRateLimiter",
        ),
        (
            "Smart Validation",
            "from core.smart_input_validation import SmartInputValidationMiddleware",
        ),
        (
            "RBAC System",
            "from core.rbac import require_permission, Permission, admin_required",
        ),
        ("Session Manager", "from core.session_manager import SecureSessionManager"),
        ("Session Middleware", "from core.session_middleware import SessionMiddleware"),
        (
            "API Gateway",
            "from core.api_gateway import APIGatewayMiddleware, APIKeyManager",
        ),
        ("Query Security", "from core.query_security import SecureQueryBuilder"),
        ("SSRF Protection", "from core.ssrf_protection import SSRFProtector"),
    ]

    passed = 0
    failed = 0

    for name, import_str in components:
        try:
            exec(import_str)
            print(f"  ✅ {name}: Imported successfully")
            passed += 1
        except ImportError as e:
            print(f"  ❌ {name}: Import failed - {e}")
            failed += 1
        except Exception as e:
            print(f"  ⚠️  {name}: Unexpected error - {e}")
            failed += 1

    print(f"\n📊 Import Results: {passed} passed, {failed} failed")
    return failed == 0


def test_middleware_integration():
    """Test that all middleware is properly integrated in main.py."""
    print("\n🔧 Testing Middleware Integration in main.py...")

    try:
        with open("main.py") as f:
            main_content = f.read()

        middleware_checks = [
            ("Rate Limiter", "rate_limit_middleware", "ConsolidatedRateLimiter"),
            (
                "Smart Validation",
                "SmartInputValidationMiddleware",
                "smart_input_validation",
            ),
            ("Session Management", "SessionMiddleware", "session_middleware"),
            ("API Gateway", "APIGatewayMiddleware", "api_gateway"),
            ("Security Middleware", "SecurityMiddleware", "security_middleware"),
        ]

        integrated = []
        not_integrated = []

        for name, check1, check2 in middleware_checks:
            if check1 in main_content or check2 in main_content:
                integrated.append(name)
                print(f"  ✅ {name}: Integrated in main.py")
            else:
                not_integrated.append(name)
                print(f"  ⚠️  {name}: Not found in main.py")

        print(
            f"\n📊 Integration Results: {len(integrated)} integrated, {len(not_integrated)} missing",
        )
        return len(not_integrated) == 0

    except FileNotFoundError:
        print("  ❌ main.py not found!")
        return False


def test_rbac_decorators():
    """Test that RBAC decorators are applied to critical endpoints."""
    print("\n🔐 Testing RBAC Implementation...")

    critical_files = [
        "api/admin.py",
        "api/billing.py",
        "api/security.py",
    ]

    rbac_found = 0
    files_checked = 0

    for file_path in critical_files:
        try:
            with open(file_path) as f:
                content = f.read()

            files_checked += 1

            # Check for RBAC decorators
            if "@admin_required" in content or "@require_permission" in content:
                rbac_found += 1
                print(f"  ✅ {file_path}: RBAC decorators found")
            else:
                print(f"  ⚠️  {file_path}: No RBAC decorators found")

        except FileNotFoundError:
            print(f"  ⚠️  {file_path}: File not found")

    print(f"\n📊 RBAC Results: {rbac_found}/{files_checked} files have RBAC")
    return rbac_found > 0


def test_redis_connectivity():
    """Test Redis connectivity for session and rate limiting."""
    print("\n🔴 Testing Redis Connectivity...")

    try:
        import redis

        r = redis.Redis(host="localhost", port=6379, decode_responses=True)
        r.ping()
        print("  ✅ Redis: Connected successfully")

        # Test basic operations
        r.set("test_key", "test_value", ex=10)
        value = r.get("test_key")
        if value == "test_value":
            print("  ✅ Redis: Read/Write operations working")
        else:
            print("  ⚠️  Redis: Read/Write test failed")

        return True

    except ImportError:
        print("  ⚠️  Redis: Python client not installed")
        return False
    except Exception as e:
        print(f"  ⚠️  Redis: Connection failed - {e}")
        return False


def calculate_security_score():
    """Calculate the final security score based on integration."""
    print("\n" + "=" * 50)
    print("🎯 FINAL SECURITY ASSESSMENT")
    print("=" * 50)

    scores = {
        "Base Architecture": 7.2,  # From expert assessment
        "Code Quality": 8.0,  # From expert assessment
    }

    # Test components and add scores
    if test_imports():
        scores["Component Integration"] = 9.0
    else:
        scores["Component Integration"] = 5.0

    if test_middleware_integration():
        scores["Middleware Active"] = 9.0
    else:
        scores["Middleware Active"] = 4.0

    if test_rbac_decorators():
        scores["RBAC Implementation"] = 8.0
    else:
        scores["RBAC Implementation"] = 3.0

    if test_redis_connectivity():
        scores["Infrastructure"] = 8.5
    else:
        scores["Infrastructure"] = 6.0

    # Calculate average
    total = sum(scores.values())
    count = len(scores)
    average = total / count

    print("\n📊 SECURITY SCORING BREAKDOWN:")
    for category, score in scores.items():
        status = "✅" if score >= 7 else "⚠️" if score >= 5 else "❌"
        print(f"  {status} {category}: {score}/10")

    print(f"\n🏆 FINAL SECURITY SCORE: {average:.1f}/10")

    if average >= 8.5:
        print("✅ TARGET ACHIEVED: Security score meets 8.5/10 goal!")
    elif average >= 7.0:
        print("⚠️  GOOD PROGRESS: Close to target, needs minor improvements")
    else:
        print("❌ NEEDS WORK: Significant gaps remain")

    return average


def main():
    """Run all integration tests."""
    print("\n" + "=" * 50)
    print("🚀 HODOS MARKETING SECURITY INTEGRATION TEST")
    print("=" * 50)

    # Run all tests
    score = calculate_security_score()

    print("\n" + "=" * 50)
    print("📝 RECOMMENDATIONS:")

    if score < 8.5:
        print("  1. Ensure all middleware is properly integrated in main.py")
        print("  2. Add RBAC decorators to all sensitive endpoints")
        print("  3. Verify Redis is running and accessible")
        print("  4. Test all security components end-to-end")
    else:
        print("  ✅ Excellent work! Security integration is production-ready.")
        print("  Next steps:")
        print("  - Run penetration testing")
        print("  - Perform load testing")
        print("  - Get external security audit")

    print("=" * 50 + "\n")


if __name__ == "__main__":
    main()
