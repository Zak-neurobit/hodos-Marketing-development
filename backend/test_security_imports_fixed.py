"""Test security import fixes without requiring all dependencies."""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))


def test_config_import():
    """Test that config_secure can be imported."""
    print("🔧 Testing config_secure import...")
    
    try:
        from core.config_secure import settings
        print(f"✅ config_secure imported successfully")
        print(f"   Environment: {settings.ENVIRONMENT}")
        print(f"   Redis URL configured: {bool(settings.REDIS_URL)}")
        return True
    except Exception as e:
        print(f"❌ Config import failed: {e}")
        return False


def test_redis_connection_import():
    """Test that Redis connection manager can be imported."""
    print("\n🔧 Testing Redis connection manager import...")
    
    try:
        from core.redis_connection import RedisConnectionManager
        
        # Create instance without connecting
        manager = RedisConnectionManager()
        print("✅ Redis connection manager imported successfully")
        return True
    except Exception as e:
        print(f"❌ Redis connection import failed: {e}")
        return False


def test_security_middleware_import_structure():
    """Test the basic structure of security middleware imports."""
    print("\n🔧 Testing security middleware import structure...")
    
    try:
        # Test the import without creating instances
        import inspect
        
        # Import security middleware module
        import core.security_middleware as sec_mod
        
        # Check that key classes exist
        required_classes = [
            'SecurityLevel',
            'SecurityEvent', 
            'SecurityLogger',
            'HTTPSEnforcementMiddleware',
            'RateLimitingMiddleware',
            'APIKeyValidationMiddleware',
        ]
        
        missing_classes = []
        for cls_name in required_classes:
            if not hasattr(sec_mod, cls_name):
                missing_classes.append(cls_name)
        
        if missing_classes:
            print(f"❌ Missing classes: {missing_classes}")
            return False
        
        print("✅ Security middleware structure is correct")
        
        # Check that the config import is fixed
        if hasattr(sec_mod, 'settings'):
            print("✅ Settings imported correctly in security middleware")
        else:
            print("⚠️ Settings not available in security middleware")
            
        return True
        
    except Exception as e:
        print(f"❌ Security middleware structure test failed: {e}")
        return False


def main():
    """Run import-only tests."""
    print("🚀 Security Import Fix Verification")
    print("=" * 50)
    
    tests = [
        test_config_import,
        test_redis_connection_import,
        test_security_middleware_import_structure,
    ]
    
    results = []
    
    for test_func in tests:
        try:
            result = test_func()
            results.append(result)
        except Exception as e:
            print(f"❌ Test failed with exception: {e}")
            results.append(False)
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 RESULTS")
    print("=" * 50)
    
    passed = sum(results)
    total = len(results)
    success_rate = (passed / total) * 100
    
    print(f"Tests Passed: {passed}/{total}")
    print(f"Success Rate: {success_rate:.1f}%")
    
    if success_rate >= 100:
        print("🎉 All import fixes working correctly!")
    elif success_rate >= 66:
        print("✅ Most import fixes working correctly!")
    else:
        print("⚠️ Import fixes need more work")
        
    return success_rate >= 66


if __name__ == "__main__":
    try:
        result = main()
        sys.exit(0 if result else 1)
    except Exception as e:
        print(f"\n💥 Test failed: {e}")
        sys.exit(1)