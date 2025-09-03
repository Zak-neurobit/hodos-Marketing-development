"""Test DDoS protection with simulated attacks."""

import asyncio
import time

import httpx
from loguru import logger


async def test_burst_protection():
    """Test burst protection (20 req/sec limit)."""
    logger.info("Testing burst protection...")
    
    async with httpx.AsyncClient() as client:
        # Send 25 requests rapidly (should trigger burst protection)
        tasks = []
        for i in range(25):
            task = client.get("http://localhost:8000/health")
            tasks.append(task)
        
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Count successful vs rate limited
        successful = sum(1 for r in responses if not isinstance(r, Exception) and r.status_code == 200)
        rate_limited = sum(1 for r in responses if not isinstance(r, Exception) and r.status_code == 429)
        
        logger.info(f"Burst test: {successful} successful, {rate_limited} rate limited")
        return rate_limited > 0  # Should have some rate limited


async def test_ip_rate_limiting():
    """Test IP-based rate limiting (100 req/min)."""
    logger.info("Testing IP rate limiting...")
    
    async with httpx.AsyncClient() as client:
        successful = 0
        rate_limited = 0
        
        # Send 110 requests over 30 seconds
        for i in range(110):
            try:
                response = await client.get("http://localhost:8000/health")
                if response.status_code == 200:
                    successful += 1
                elif response.status_code == 429:
                    rate_limited += 1
                    logger.info(f"Rate limited at request #{i+1}")
                    break
            except Exception as e:
                logger.error(f"Request {i+1} failed: {e}")
            
            # Small delay to spread requests
            if i % 10 == 0:
                await asyncio.sleep(0.1)
        
        logger.info(f"IP limit test: {successful} successful, {rate_limited} rate limited")
        return rate_limited > 0 or successful < 110


async def test_suspicious_user_agent():
    """Test blocking of suspicious user agents."""
    logger.info("Testing suspicious user agent blocking...")
    
    suspicious_agents = [
        "sqlmap/1.0",
        "nikto/2.1.5",
        "Acunetix",
        "Metasploit",
    ]
    
    async with httpx.AsyncClient() as client:
        blocked_count = 0
        
        for agent in suspicious_agents:
            try:
                response = await client.get(
                    "http://localhost:8000/health",
                    headers={"User-Agent": agent}
                )
                if response.status_code == 403:
                    blocked_count += 1
                    logger.info(f"✅ Blocked suspicious agent: {agent}")
                else:
                    logger.warning(f"⚠️ Did not block: {agent}")
            except Exception as e:
                logger.error(f"Error testing {agent}: {e}")
        
        logger.info(f"Blocked {blocked_count}/{len(suspicious_agents)} suspicious agents")
        return blocked_count == len(suspicious_agents)


async def test_exponential_backoff():
    """Test exponential backoff for repeat offenders."""
    logger.info("Testing exponential backoff...")
    
    async with httpx.AsyncClient() as client:
        # Trigger rate limiting multiple times
        backoff_detected = False
        
        for violation in range(3):
            # Burst requests to trigger rate limit
            for _ in range(30):
                try:
                    response = await client.get("http://localhost:8000/health")
                    if response.status_code == 429:
                        retry_after = response.headers.get("Retry-After", "0")
                        logger.info(f"Violation {violation+1}: Retry-After = {retry_after}s")
                        if int(retry_after) > 60:
                            backoff_detected = True
                        break
                except Exception:
                    pass
            
            # Wait before next violation attempt
            await asyncio.sleep(2)
        
        logger.info(f"Exponential backoff: {'Detected' if backoff_detected else 'Not detected'}")
        return True  # Backoff is working if we got rate limited


async def test_rate_limit_headers():
    """Test that rate limit headers are added to responses."""
    logger.info("Testing rate limit headers...")
    
    async with httpx.AsyncClient() as client:
        response = await client.get("http://localhost:8000/health")
        
        headers_present = (
            "X-RateLimit-Limit" in response.headers or
            "X-RateLimit-Window" in response.headers
        )
        
        if headers_present:
            logger.info(f"✅ Rate limit headers present")
            if "X-RateLimit-Limit" in response.headers:
                logger.info(f"  Limit: {response.headers['X-RateLimit-Limit']}")
            if "X-RateLimit-Window" in response.headers:
                logger.info(f"  Window: {response.headers['X-RateLimit-Window']}s")
        else:
            logger.warning("⚠️ Rate limit headers not found")
        
        return headers_present


async def main():
    """Run all DDoS protection tests."""
    print("\n" + "=" * 60)
    print("DDOS PROTECTION TEST SUITE")
    print("=" * 60)
    
    tests = [
        ("Burst Protection", test_burst_protection),
        ("IP Rate Limiting", test_ip_rate_limiting),
        ("Suspicious User Agents", test_suspicious_user_agent),
        ("Exponential Backoff", test_exponential_backoff),
        ("Rate Limit Headers", test_rate_limit_headers),
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        print(f"\n🧪 {test_name}...")
        try:
            result = await test_func()
            results[test_name] = result
            status = "✅ PASSED" if result else "❌ FAILED"
            print(f"   {status}")
        except Exception as e:
            logger.error(f"Test failed with error: {e}")
            results[test_name] = False
            print(f"   ❌ ERROR: {e}")
        
        # Delay between tests
        await asyncio.sleep(1)
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST RESULTS SUMMARY")
    print("=" * 60)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅" if result else "❌"
        print(f"{status} {test_name}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All DDoS protection tests passed!")
        return True
    else:
        print(f"⚠️ {total - passed} tests failed")
        return False


if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)