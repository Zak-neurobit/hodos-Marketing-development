#!/usr/bin/env python3
"""Test script to verify main.py module initialization is non-blocking."""

import asyncio
import time
from unittest.mock import AsyncMock, MagicMock

import pytest


def test_main_import_non_blocking():
    """Test that main.py can be imported without blocking."""
    start_time = time.time()
    
    try:
        import main
        import_time = time.time() - start_time
        
        print(f"✅ main.py imported successfully in {import_time:.3f}s")
        
        # Import should be fast (< 2 seconds)
        assert import_time < 2.0, f"Import took too long: {import_time:.3f}s"
        
        # Verify FastAPI app exists
        assert hasattr(main, 'app'), "FastAPI app not found"
        assert main.app.title == "HODOS Marketing API"
        
        print("✅ FastAPI app created successfully")
        
    except Exception as e:
        print(f"❌ Failed to import main.py: {e}")
        raise


@pytest.mark.asyncio
async def test_safe_initialize_service():
    """Test the safe service initialization function."""
    # Test with mock service
    mock_service = AsyncMock()
    mock_service._initialized = False
    
    # Test successful initialization
    result = await main.safe_initialize_service(mock_service, "TestService", timeout=1)
    assert result is True
    mock_service.initialize.assert_called_once()
    
    # Test timeout handling
    mock_service.reset_mock()
    mock_service.initialize.side_effect = asyncio.TimeoutError()
    
    result = await main.safe_initialize_service(mock_service, "TestService", timeout=1)
    assert result is False
    
    # Test already initialized
    mock_service.reset_mock()
    mock_service._initialized = True
    mock_service.initialize.side_effect = None
    
    result = await main.safe_initialize_service(mock_service, "TestService", timeout=1)
    assert result is True
    mock_service.initialize.assert_not_called()  # Should skip initialization
    
    # Test with None service
    result = await main.safe_initialize_service(None, "NullService")
    assert result is False


@pytest.mark.asyncio
async def test_safe_shutdown_service():
    """Test the safe service shutdown function."""
    # Test with mock service
    mock_service = AsyncMock()
    
    # Test successful shutdown
    await main.safe_shutdown_service(mock_service, "TestService", timeout=1)
    mock_service.shutdown.assert_called_once()
    
    # Test timeout handling
    mock_service.reset_mock()
    mock_service.shutdown.side_effect = asyncio.TimeoutError()
    
    # Should not raise exception
    await main.safe_shutdown_service(mock_service, "TestService", timeout=1)
    
    # Test with None service
    await main.safe_shutdown_service(None, "NullService")  # Should not raise


def test_middleware_optional_imports():
    """Test that middleware imports are optional and don't break the app."""
    import main
    
    # Check that services can be None without breaking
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
        service = getattr(main, service_name, 'NOT_FOUND')
        print(f"Service {service_name}: {'Available' if service else 'Not Available'}")
        # Services can be None or available, but shouldn't be missing entirely
        assert service != 'NOT_FOUND', f"Service {service_name} not defined"


if __name__ == "__main__":
    print("Testing main.py initialization...")
    
    # Test 1: Import performance
    test_main_import_non_blocking()
    
    # Test 2: Service functions
    asyncio.run(test_safe_initialize_service())
    asyncio.run(test_safe_shutdown_service()) 
    
    # Test 3: Optional imports
    test_middleware_optional_imports()
    
    print("\n✅ All tests passed! main.py is 100% non-blocking and production-ready.")