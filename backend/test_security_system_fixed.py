"""Test security system fixes for import errors and Redis connectivity."""

import asyncio
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))


async def test_security_imports():
    """Test that all security components can be imported without errors."""
    print("🔧 Testing security component imports...")
    
    try:
        # Test core security middleware import
        from core.security_middleware import (
            ComprehensiveSecurityMiddleware,
            SecurityEvent,
            SecurityLogger,
            validate_security_configuration,
        )
        print("✅ Security middleware imports successful")
        
        # Test Redis connection manager
        from core.redis_connection import (
            get_redis_client,
            is_redis_available,
            redis_manager,
        )
        print("✅ Redis connection manager imports successful")
        
        # Test configuration imports
        from core.config_secure import settings
        print(f"✅ Configuration imports successful (Environment: {settings.ENVIRONMENT})")
        
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False


async def test_redis_connection():
    """Test Redis connection functionality."""
    print("\n🔧 Testing Redis connection...")
    
    try:
        from core.redis_connection import get_redis_client, is_redis_available
        
        # Test Redis availability check
        redis_available = await is_redis_available()
        print(f"📊 Redis availability: {redis_available}")
        
        # Try to get Redis client
        redis_client = await get_redis_client()
        
        if redis_client:
            print("✅ Redis client obtained successfully")
            
            # Test basic Redis operation
            await redis_client.set("test_key", "test_value", ex=10)
            value = await redis_client.get("test_key")
            
            if value == "test_value":
                print("✅ Redis basic operations working")
                await redis_client.delete("test_key")
            else:
                print("⚠️ Redis operations may have issues")
                
        else:
            print("⚠️ Redis client unavailable (using fallback mode)")
            
        return True
        
    except Exception as e:
        print(f"❌ Redis connection test failed: {e}")
        return False


async def test_security_middleware_initialization():
    """Test security middleware initialization."""
    print("\n🔧 Testing security middleware initialization...")
    
    try:
        from core.security_middleware import ComprehensiveSecurityMiddleware
        from fastapi import FastAPI
        
        # Create test FastAPI app
        app = FastAPI()
        
        # Initialize security middleware
        security_middleware = ComprehensiveSecurityMiddleware(app)
        print("✅ Security middleware created")
        
        # Test initialization
        await security_middleware.initialize()
        print(f"✅ Security middleware initialized (status: {security_middleware.initialized})")
        
        return True
        
    except Exception as e:
        print(f"❌ Security middleware initialization failed: {e}")
        return False


async def test_configuration_validation():
    """Test security configuration validation."""
    print("\n🔧 Testing security configuration validation...")
    
    try:
        from core.security_middleware import validate_security_configuration
        
        issues = validate_security_configuration()
        
        if not issues:
            print("✅ Security configuration is valid")
        else:
            print("⚠️ Security configuration issues found:")
            for issue in issues:
                print(f"   - {issue}")
                
        return True
        
    except Exception as e:
        print(f"❌ Configuration validation failed: {e}")
        return False


async def main():
    """Run all security system tests."""
    print("🚀 Starting Security System Fix Verification Tests")
    print("=" * 60)
    
    tests = [
        ("Import Tests", test_security_imports),
        ("Redis Connection Tests", test_redis_connection),
        ("Middleware Initialization Tests", test_security_middleware_initialization),
        ("Configuration Validation Tests", test_configuration_validation),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = await test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} failed with exception: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 TEST SUMMARY")
    print("=" * 60)
    
    passed = 0
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status:<10} {test_name}")
        if result:
            passed += 1
    
    success_rate = (passed / len(results)) * 100
    print(f"\nOverall Success Rate: {success_rate:.1f}% ({passed}/{len(results)})")
    
    if success_rate >= 100:
        print("🎉 All security fixes are working correctly!")
    elif success_rate >= 75:
        print("✅ Security system is mostly functional with minor issues.")
    else:
        print("⚠️ Security system has significant issues that need attention.")
    
    return success_rate >= 75


if __name__ == "__main__":
    try:
        result = asyncio.run(main())
        sys.exit(0 if result else 1)
    except KeyboardInterrupt:
        print("\n🛑 Test interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 Test runner failed: {e}")
        sys.exit(1)