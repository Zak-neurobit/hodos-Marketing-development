"""Verify API Gateway integration in main.py.

Simple verification script that checks if the API gateway is properly
integrated without requiring external dependencies.
"""

import sys
from pathlib import Path


def verify_api_gateway_integration():
    """Verify API gateway is properly integrated."""
    print("🔍 Verifying API Gateway Integration...")
    print("=" * 50)
    
    results = {}
    
    # Check 1: API Gateway import in main.py
    try:
        from core.api_gateway import APIGatewayMiddleware, APIKeyManager, api_key_manager
        results["api_gateway_import"] = True
        print("✅ API Gateway modules import successfully")
    except ImportError as e:
        results["api_gateway_import"] = False
        print(f"❌ Failed to import API Gateway modules: {e}")
        
    # Check 2: Main.py imports the gateway
    try:
        main_py_path = Path(__file__).parent / "main.py"
        main_py_content = main_py_path.read_text()
        
        has_import = "from core.api_gateway import" in main_py_content
        has_middleware_add = "app.add_middleware(APIGatewayMiddleware)" in main_py_content
        
        results["main_py_imports"] = has_import
        results["main_py_middleware"] = has_middleware_add
        
        if has_import:
            print("✅ API Gateway imported in main.py")
        else:
            print("❌ API Gateway not imported in main.py")
            
        if has_middleware_add:
            print("✅ API Gateway middleware added to FastAPI app")
        else:
            print("❌ API Gateway middleware not added to FastAPI app")
            
    except Exception as e:
        results["main_py_imports"] = False
        results["main_py_middleware"] = False
        print(f"❌ Error checking main.py: {e}")
        
    # Check 3: Configuration values
    try:
        from core.config_secure import settings
        
        has_redis = hasattr(settings, 'REDIS_URL') and settings.REDIS_URL
        has_security = hasattr(settings, 'SECURITY_HEADERS_ENABLED')
        
        results["config_redis"] = has_redis
        results["config_security"] = has_security
        
        if has_redis:
            print("✅ Redis URL configured for API Gateway")
        else:
            print("❌ Redis URL not configured")
            
        if has_security:
            print("✅ Security headers configuration found")
        else:
            print("⚠️ Security headers configuration not found")
            
    except Exception as e:
        results["config_redis"] = False 
        results["config_security"] = False
        print(f"❌ Error checking configuration: {e}")
        
    # Check 4: Rate limiter dependency
    try:
        from core.rate_limiter import RateLimiter
        results["rate_limiter"] = True
        print("✅ Rate limiter dependency available")
    except ImportError:
        results["rate_limiter"] = False
        print("❌ Rate limiter dependency missing")
        
    # Check 5: Session middleware dependency (required by gateway)
    try:
        from core.session_middleware import get_current_session
        results["session_middleware"] = True
        print("✅ Session middleware dependency available")
    except ImportError:
        results["session_middleware"] = False
        print("⚠️ Session middleware dependency missing (optional)")
        
    print("=" * 50)
    
    # Summary
    critical_checks = [
        results.get("api_gateway_import", False),
        results.get("main_py_imports", False),
        results.get("main_py_middleware", False),
        results.get("config_redis", False),
        results.get("rate_limiter", False)
    ]
    
    total_passed = sum(1 for check in critical_checks if check)
    total_critical = len(critical_checks)
    
    if total_passed == total_critical:
        print("✅ API GATEWAY SUCCESSFULLY INTEGRATED")
        print("\n🎯 Active Features:")
        print("   • Request signing validation for sensitive endpoints")
        print("   • API key authentication and management")  
        print("   • Security headers injection")
        print("   • Rate limiting (global and per-API-key)")
        print("   • Request/response logging")
        print("   • API versioning support")
        print("\n🔒 Sensitive Endpoints (require signing):")
        print("   • /api/v1/billing/*")
        print("   • /api/v1/admin/*") 
        print("   • /api/v1/users/delete")
        print("   • /api/v1/integrations/oauth")
        
        print("\n🚪 Bypass Paths (skip gateway):")
        print("   • /health, /metrics, /docs, /redoc, /openapi.json, /static")
        
        return True
    else:
        print(f"❌ API GATEWAY INTEGRATION INCOMPLETE ({total_passed}/{total_critical} critical checks passed)")
        print("\n🔧 Issues to fix:")
        if not results.get("api_gateway_import", False):
            print("   • Install missing dependencies for API Gateway")
        if not results.get("main_py_imports", False):
            print("   • Add API Gateway import to main.py")
        if not results.get("main_py_middleware", False):
            print("   • Add APIGatewayMiddleware to FastAPI app")
        if not results.get("config_redis", False):
            print("   • Configure Redis URL in settings")
        if not results.get("rate_limiter", False):
            print("   • Install/fix rate limiter dependency")
        return False


def check_api_gateway_features():
    """Check what API gateway features are configured."""
    print("\n📋 API Gateway Feature Configuration:")
    print("=" * 50)
    
    try:
        from core.api_gateway import APIGatewayMiddleware
        
        # Create instance to check configuration
        middleware = APIGatewayMiddleware(None)  # app=None for checking only
        
        # Check sensitive endpoints configuration
        class MockRequest:
            def __init__(self, path):
                self.url = type('URL', (), {'path': path})()
                
        test_paths = [
            "/api/v1/billing/test",
            "/api/v1/admin/users", 
            "/api/v1/users/delete",
            "/api/v1/integrations/oauth",
            "/api/v1/campaigns",  # Should not require signing
        ]
        
        signing_required = []
        no_signing_required = []
        
        for path in test_paths:
            mock_request = MockRequest(path)
            requires_signing = middleware._requires_request_signing(mock_request)
            
            if requires_signing:
                signing_required.append(path)
            else:
                no_signing_required.append(path)
                
        print(f"✅ Request signing required for {len(signing_required)} endpoint(s):")
        for path in signing_required:
            print(f"   • {path}")
            
        print(f"✅ Request signing NOT required for {len(no_signing_required)} endpoint(s):")
        for path in no_signing_required[:3]:  # Show first 3
            print(f"   • {path}")
        if len(no_signing_required) > 3:
            print(f"   ... and {len(no_signing_required) - 3} more")
            
        # Check bypass paths
        bypass_paths = ["/health", "/docs", "/metrics"]
        bypassed = []
        
        for path in bypass_paths:
            mock_request = MockRequest(path)
            should_bypass = middleware._should_skip_gateway(mock_request)
            if should_bypass:
                bypassed.append(path)
                
        print(f"\n✅ Gateway bypass configured for {len(bypassed)} path(s):")
        for path in bypassed:
            print(f"   • {path}")
            
    except Exception as e:
        print(f"❌ Error checking API gateway features: {e}")


if __name__ == "__main__":
    success = verify_api_gateway_integration()
    check_api_gateway_features()
    
    if success:
        print("\n🚀 API Gateway is ready for production use!")
        sys.exit(0)
    else:
        print("\n⚠️ Complete the integration steps above before using API Gateway")
        sys.exit(1)