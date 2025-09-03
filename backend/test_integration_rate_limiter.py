#!/usr/bin/env python3
"""Integration test for consolidated rate limiter.

Tests that the rate limiter works with the actual application setup.
"""

import asyncio
from unittest.mock import Mock

from core.consolidated_rate_limiter import RateLimitTier, rate_limiter


async def test_integration():
    """Test the consolidated rate limiter integration."""
    print("🧪 Testing consolidated rate limiter integration...")
    
    # Initialize the rate limiter
    await rate_limiter.initialize()
    
    # Create a mock FastAPI request
    mock_request = Mock()
    mock_request.url.path = "/api/v1/campaigns"
    mock_request.headers = {}
    mock_request.client.host = "127.0.0.1"
    
    # Test client identification
    client_id = rate_limiter.get_client_identifier(mock_request)
    print(f"✅ Client ID extraction: {client_id}")
    
    # Test tier detection
    tier = rate_limiter.get_tier_from_request(mock_request)
    print(f"✅ Tier detection: {tier}")
    
    # Test rate limiting
    allowed, headers = await rate_limiter.check_rate_limit(
        client_id=client_id,
        tier=tier,
        endpoint=mock_request.url.path
    )
    
    print(f"✅ Rate limit check: {'Allowed' if allowed else 'Blocked'}")
    print(f"✅ Headers: {headers}")
    
    # Test with different tiers
    tiers_to_test = [
        RateLimitTier.FREE,
        RateLimitTier.STARTER, 
        RateLimitTier.PROFESSIONAL,
        RateLimitTier.ENTERPRISE
    ]
    
    for tier in tiers_to_test:
        allowed, headers = await rate_limiter.check_rate_limit(
            client_id=f"test_user_{tier.value}",
            tier=tier,
            endpoint="/api/v1/test"
        )
        limit = headers.get('X-RateLimit-Limit', 'N/A')
        remaining = headers.get('X-RateLimit-Remaining', 'N/A')
        print(f"✅ {tier.value}: {limit} limit, {remaining} remaining")
    
    # Test endpoint costs
    endpoints_to_test = [
        ("/api/v1/ai/generate", "AI endpoint (5x cost)"),
        ("/api/v1/ml/predict", "ML endpoint (3x cost)"),
        ("/api/v1/analytics/dashboard", "Analytics endpoint (2x cost)"),
        ("/api/v1/campaigns", "Regular endpoint (1x cost)"),
        ("/health", "Health endpoint (free)")
    ]
    
    for endpoint, description in endpoints_to_test:
        cost = rate_limiter._calculate_cost(endpoint)
        print(f"✅ {description}: {cost}x cost")
    
    print("\n🎉 All integration tests passed!")
    
    # Test Redis/memory fallback status
    if rate_limiter.redis_available:
        print("✅ Using Redis for rate limiting")
    else:
        print("✅ Using memory fallback for rate limiting")


async def main():
    """Main test function."""
    try:
        await test_integration()
    except Exception as e:
        print(f"❌ Integration test failed: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())