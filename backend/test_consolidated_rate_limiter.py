#!/usr/bin/env python3
"""Test script for the consolidated rate limiter.

Tests both Redis and memory fallback functionality.
"""

import asyncio
import time
from unittest.mock import Mock

from core.consolidated_rate_limiter import (
    ConsolidatedRateLimiter,
    InMemoryRateLimiter,
    RateLimitTier,
    rate_limiter,
)


async def test_memory_fallback():
    """Test in-memory rate limiter fallback."""
    print("🧪 Testing in-memory rate limiter...")
    
    # Create a limiter with no Redis
    limiter = ConsolidatedRateLimiter()
    limiter.redis_available = False
    
    client_id = "test_user_123"
    tier = RateLimitTier.FREE
    
    # Test normal requests
    for i in range(5):
        allowed, headers = await limiter.check_rate_limit(
            client_id=client_id,
            tier=tier,
            endpoint="/api/test"
        )
        print(f"  Request {i+1}: {'✅ Allowed' if allowed else '❌ Blocked'}")
        print(f"    Headers: {headers}")
        assert allowed, f"Request {i+1} should be allowed"
    
    # Test rate limit enforcement
    print("\n  Testing rate limit enforcement...")
    
    # Exhaust the per-minute limit (60 for FREE tier)
    allowed_count = 0
    for i in range(70):
        allowed, headers = await limiter.check_rate_limit(
            client_id=client_id,
            tier=tier,
            endpoint="/api/test"
        )
        if allowed:
            allowed_count += 1
        else:
            print(f"  First rate limit hit at request {i+6} (total allowed: {allowed_count})")
            print(f"    Headers: {headers}")
            break
    
    print("✅ Memory fallback test completed\n")


async def test_redis_functionality():
    """Test Redis-based rate limiting."""
    print("🧪 Testing Redis rate limiter...")
    
    try:
        # Initialize the global rate limiter
        await rate_limiter.initialize()
        
        if not rate_limiter.redis_available:
            print("⚠️  Redis not available, skipping Redis tests")
            return
        
        client_id = "redis_test_user"
        tier = RateLimitTier.PROFESSIONAL
        
        # Test normal requests
        for i in range(5):
            allowed, headers = await rate_limiter.check_rate_limit(
                client_id=client_id,
                tier=tier,
                endpoint="/api/test"
            )
            print(f"  Request {i+1}: {'✅ Allowed' if allowed else '❌ Blocked'}")
            print(f"    Headers: {headers}")
            assert allowed, f"Request {i+1} should be allowed"
        
        # Test endpoint costs
        print("\n  Testing endpoint costs...")
        
        # AI endpoint (costs 5x)
        allowed, headers = await rate_limiter.check_rate_limit(
            client_id=client_id,
            tier=tier,
            endpoint="/api/v1/ai/generate"
        )
        print(f"  AI endpoint: {'✅ Allowed' if allowed else '❌ Blocked'}")
        print(f"    Cost: {headers.get('X-RateLimit-Cost', 'N/A')}")
        
        # Free endpoint (costs 0)
        allowed, headers = await rate_limiter.check_rate_limit(
            client_id=client_id,
            tier=tier,
            endpoint="/health"
        )
        print(f"  Health endpoint: {'✅ Allowed' if allowed else '❌ Blocked'}")
        print(f"    Headers: {headers}")
        
        print("✅ Redis functionality test completed\n")
        
    except Exception as e:
        print(f"❌ Redis test failed: {e}")


async def test_tier_differences():
    """Test different tier limits."""
    print("🧪 Testing tier differences...")
    
    limiter = ConsolidatedRateLimiter()
    limiter.redis_available = False  # Use memory fallback for consistency
    
    tiers = [
        (RateLimitTier.FREE, "free"),
        (RateLimitTier.STARTER, "starter"),
        (RateLimitTier.PROFESSIONAL, "professional"),
        (RateLimitTier.ENTERPRISE, "enterprise")
    ]
    
    for tier, tier_name in tiers:
        limits = limiter.tier_limits[tier]
        print(f"  {tier_name.upper()}: {limits['per_minute']}/min, {limits['per_hour']}/hour, {limits['concurrent']} concurrent")
    
    print("✅ Tier differences test completed\n")


async def test_concurrent_limits():
    """Test concurrent request limits."""
    print("🧪 Testing concurrent request limits...")
    
    limiter = ConsolidatedRateLimiter()
    limiter.redis_available = False
    
    client_id = "concurrent_test_user"
    tier = RateLimitTier.FREE  # 5 concurrent requests max
    
    # Simulate concurrent requests
    tasks = []
    for i in range(10):
        task = limiter.check_rate_limit(
            client_id=client_id,
            tier=tier,
            endpoint="/api/test"
        )
        tasks.append(task)
    
    results = await asyncio.gather(*tasks)
    
    allowed_count = sum(1 for allowed, _ in results if allowed)
    blocked_count = len(results) - allowed_count
    
    print(f"  Concurrent requests: {allowed_count} allowed, {blocked_count} blocked")
    
    # Cleanup
    for _ in range(allowed_count):
        await limiter.release_concurrent(client_id)
    
    print("✅ Concurrent limits test completed\n")


async def test_request_simulation():
    """Test with mock FastAPI request objects."""
    print("🧪 Testing with FastAPI request simulation...")
    
    # Mock a FastAPI request
    mock_request = Mock()
    mock_request.url.path = "/api/v1/analytics/dashboard"
    mock_request.headers = {"X-API-Key": "test_api_key_123"}
    mock_request.client.host = "192.168.1.100"
    mock_request.state = Mock()
    
    # Test client identification
    client_id = rate_limiter.get_client_identifier(mock_request)
    print(f"  Client ID from request: {client_id}")
    
    # Test tier detection
    tier = rate_limiter.get_tier_from_request(mock_request)
    print(f"  Detected tier: {tier.value}")
    
    # Test endpoint cost calculation
    cost = rate_limiter._calculate_cost("/api/v1/ai/generate")
    print(f"  AI endpoint cost: {cost}")
    
    cost = rate_limiter._calculate_cost("/api/v1/analytics/report")
    print(f"  Analytics endpoint cost: {cost}")
    
    cost = rate_limiter._calculate_cost("/health")
    print(f"  Health endpoint cost: {cost}")
    
    print("✅ Request simulation test completed\n")


async def main():
    """Run all tests."""
    print("🚀 Starting consolidated rate limiter tests...\n")
    
    try:
        await test_memory_fallback()
        await test_redis_functionality()
        await test_tier_differences()
        await test_concurrent_limits()
        await test_request_simulation()
        
        print("🎉 All tests completed successfully!")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())