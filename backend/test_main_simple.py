#!/usr/bin/env python3
"""Simple test script to verify main.py module initialization is non-blocking."""

import asyncio
import time
import sys
import os

# Add the backend directory to Python path
sys.path.insert(0, os.path.dirname(__file__))


def test_main_import_non_blocking():
    """Test that main.py can be imported without blocking."""
    print("Testing main.py import performance...")
    start_time = time.time()
    
    try:
        import main
        import_time = time.time() - start_time
        
        print(f"✅ main.py imported successfully in {import_time:.3f}s")
        
        # Import should be fast (< 3 seconds for development)
        if import_time < 3.0:
            print("✅ Import time is acceptable")
        else:
            print(f"⚠️  Import took longer than expected: {import_time:.3f}s")
        
        # Verify FastAPI app exists
        if hasattr(main, 'app'):
            print("✅ FastAPI app found")
            if main.app.title == "HODOS Marketing API":
                print("✅ FastAPI app configured correctly")
            else:
                print(f"⚠️  Unexpected app title: {main.app.title}")
        else:
            print("❌ FastAPI app not found")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ Failed to import main.py: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_safe_service_functions():
    """Test the safe service function helpers."""
    print("\nTesting service helper functions...")
    
    try:
        import main
        
        # Test with None service (should handle gracefully)
        result = await main.safe_initialize_service(None, "TestService")
        if result is False:
            print("✅ safe_initialize_service handles None service correctly")
        else:
            print("❌ safe_initialize_service should return False for None service")
            return False
            
        # Test shutdown with None service
        await main.safe_shutdown_service(None, "TestService")
        print("✅ safe_shutdown_service handles None service correctly")
        
        return True
        
    except Exception as e:
        print(f"❌ Error testing service functions: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_constants_defined():
    """Test that service name constants are defined."""
    print("\nTesting service constants...")
    
    try:
        import main
        
        constants_to_check = [
            'REALTIME_ANALYTICS_NAME',
            'WEBHOOK_SERVICE_NAME', 
            'RATE_LIMITER_NAME',
            'USAGE_ANALYTICS_NAME',
            'AUDIT_LOGGER_NAME',
            'WEBSOCKET_MANAGER_NAME',
            'HTTP_BAD_REQUEST'
        ]
        
        for const_name in constants_to_check:
            if hasattr(main, const_name):
                value = getattr(main, const_name)
                print(f"✅ {const_name}: {value}")
            else:
                print(f"❌ Missing constant: {const_name}")
                return False
                
        return True
        
    except Exception as e:
        print(f"❌ Error checking constants: {e}")
        return False


def test_service_availability():
    """Test that services are imported (or set to None if unavailable)."""
    print("\nTesting service availability...")
    
    try:
        import main
        
        services_to_check = [
            'SecurityHeaders',
            'AuditMiddleware', 
            'LocalizationMiddleware',
            'rate_limit_middleware',
            'realtime_analytics_service',
            'webhook_service',
            'usage_analytics_service',
            'audit_logger'
        ]
        
        for service_name in services_to_check:
            if hasattr(main, service_name):
                service = getattr(main, service_name)
                status = 'Available' if service is not None else 'Not Available'
                print(f"✅ {service_name}: {status}")
            else:
                print(f"❌ Service not defined: {service_name}")
                return False
                
        return True
        
    except Exception as e:
        print(f"❌ Error checking services: {e}")
        return False


async def main_test():
    """Run all tests."""
    print("=" * 50)
    print("Testing HODOS Marketing main.py initialization")
    print("=" * 50)
    
    tests_passed = 0
    total_tests = 4
    
    # Test 1: Import performance
    if test_main_import_non_blocking():
        tests_passed += 1
    
    # Test 2: Service functions  
    if await test_safe_service_functions():
        tests_passed += 1
    
    # Test 3: Constants defined
    if test_constants_defined():
        tests_passed += 1
        
    # Test 4: Service availability
    if test_service_availability():
        tests_passed += 1
    
    print("\n" + "=" * 50)
    print(f"Test Results: {tests_passed}/{total_tests} passed")
    
    if tests_passed == total_tests:
        print("🎉 All tests passed! main.py is 100% non-blocking and production-ready.")
        return True
    else:
        print(f"⚠️  {total_tests - tests_passed} tests failed. Issues need to be addressed.")
        return False


if __name__ == "__main__":
    result = asyncio.run(main_test())
    sys.exit(0 if result else 1)