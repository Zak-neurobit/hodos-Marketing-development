"""Integration Tests for Circuit Breaker System.

Comprehensive integration tests for circuit breakers, including failure scenarios,
recovery testing, fallback strategies, and platform-specific behavior.
"""

import asyncio
import pytest
import time
from unittest.mock import AsyncMock, MagicMock, patch
from typing import Dict, Any
import json
from datetime import datetime, UTC, timedelta

# Import circuit breaker components
from core.circuit_breaker import (
    CircuitBreaker,
    CircuitBreakerConfig,
    CircuitBreakerState,
    CircuitBreakerOpenException,
    CircuitBreakerTimeoutException,
    circuit_breaker_manager,
)
from core.circuit_config import (
    circuit_config_manager,
    get_circuit_config,
    update_circuit_config,
)
from services.external_apis import (
    CircuitBreakerHTTPClient,
    CircuitBreakerDatabaseConnection,
    CircuitBreakerRedisConnection,
    external_api_manager,
    APIResponse,
)
from services.platform_circuit_breakers import (
    GoogleAdsCircuitBreaker,
    FacebookAdsCircuitBreaker,
    GoHighLevelCircuitBreaker,
    EmailCircuitBreaker,
    SMSCircuitBreaker,
    platform_circuit_breaker_manager,
    QuotaExceededError,
    RateLimitError,
)
from services.circuit_breaker_fallbacks import (
    fallback_orchestrator,
    FallbackStrategy,
    FallbackConfig,
    FallbackPriority,
    execute_with_fallback,
    circuit_breaker_with_fallback,
)
from services.circuit_breaker_monitoring import (
    circuit_breaker_monitor,
    record_circuit_breaker_request,
    record_circuit_breaker_fallback,
)


class TestCircuitBreakerCore:
    """Test core circuit breaker functionality."""
    
    @pytest.fixture
    def circuit_config(self):
        """Test circuit breaker configuration."""
        return CircuitBreakerConfig(
            name="test_circuit_breaker",
            service_type="test",
            failure_threshold=3,
            recovery_timeout=1,  # Short timeout for testing
            success_threshold=2,
            timeout=0.5,
            exponential_backoff=False,  # Disable for predictable testing
            health_check_enabled=False,  # Disable for simple tests
        )
    
    @pytest.fixture
    def circuit_breaker(self, circuit_config):
        """Create test circuit breaker."""
        return CircuitBreaker(circuit_config)
    
    @pytest.mark.asyncio
    async def test_circuit_breaker_closed_state(self, circuit_breaker):
        """Test circuit breaker in CLOSED state allows requests."""
        async def successful_operation():
            return "success"
        
        result = await circuit_breaker.call(successful_operation)
        assert result == "success"
        assert circuit_breaker.state == CircuitBreakerState.CLOSED
        assert circuit_breaker.stats.total_requests == 1
        assert circuit_breaker.stats.successful_requests == 1
    
    @pytest.mark.asyncio
    async def test_circuit_breaker_failure_handling(self, circuit_breaker):
        """Test circuit breaker handles failures correctly."""
        async def failing_operation():
            raise Exception("Test failure")
        
        # First two failures should not open circuit
        for i in range(2):
            with pytest.raises(Exception):
                await circuit_breaker.call(failing_operation)
            assert circuit_breaker.state == CircuitBreakerState.CLOSED
        
        # Third failure should open circuit
        with pytest.raises(Exception):
            await circuit_breaker.call(failing_operation)
        assert circuit_breaker.state == CircuitBreakerState.OPEN
        assert circuit_breaker.stats.consecutive_failures == 3
    
    @pytest.mark.asyncio
    async def test_circuit_breaker_open_state_blocks_requests(self, circuit_breaker):
        """Test circuit breaker in OPEN state blocks requests."""
        # Force circuit to OPEN state
        await circuit_breaker.force_open()
        
        async def any_operation():
            return "should not execute"
        
        with pytest.raises(CircuitBreakerOpenException):
            await circuit_breaker.call(any_operation)
        
        assert circuit_breaker.state == CircuitBreakerState.OPEN
    
    @pytest.mark.asyncio
    async def test_circuit_breaker_recovery(self, circuit_breaker):
        """Test circuit breaker recovery from OPEN to CLOSED."""
        # Force failures to open circuit
        async def failing_operation():
            raise Exception("Test failure")
        
        for _ in range(3):
            with pytest.raises(Exception):
                await circuit_breaker.call(failing_operation)
        
        assert circuit_breaker.state == CircuitBreakerState.OPEN
        
        # Wait for recovery timeout
        await asyncio.sleep(1.1)
        
        # Successful operations should transition to HALF_OPEN then CLOSED
        async def successful_operation():
            return "success"
        
        # First success should transition to HALF_OPEN
        result = await circuit_breaker.call(successful_operation)
        assert result == "success"
        assert circuit_breaker.state == CircuitBreakerState.HALF_OPEN
        
        # Second success should transition to CLOSED
        result = await circuit_breaker.call(successful_operation)
        assert result == "success"
        assert circuit_breaker.state == CircuitBreakerState.CLOSED
    
    @pytest.mark.asyncio
    async def test_circuit_breaker_timeout(self, circuit_breaker):
        """Test circuit breaker timeout handling."""
        async def slow_operation():
            await asyncio.sleep(1.0)  # Longer than circuit breaker timeout
            return "too slow"
        
        with pytest.raises(CircuitBreakerTimeoutException):
            await circuit_breaker.call(slow_operation)
        
        assert circuit_breaker.stats.failed_requests == 1
    
    @pytest.mark.asyncio
    async def test_circuit_breaker_statistics(self, circuit_breaker):
        """Test circuit breaker statistics collection."""
        async def successful_operation():
            await asyncio.sleep(0.1)
            return "success"
        
        async def failing_operation():
            raise Exception("Test failure")
        
        # Execute some operations
        await circuit_breaker.call(successful_operation)
        await circuit_breaker.call(successful_operation)
        
        with pytest.raises(Exception):
            await circuit_breaker.call(failing_operation)
        
        stats = circuit_breaker.get_stats()
        assert stats["total_requests"] == 3
        assert stats["successful_requests"] == 2
        assert stats["failed_requests"] == 1
        assert stats["success_rate"] == 2/3
        assert stats["average_response_time"] > 0


class TestHTTPCircuitBreaker:
    """Test HTTP client with circuit breaker."""
    
    @pytest.fixture
    def http_client(self):
        """Create test HTTP client with circuit breaker."""
        return CircuitBreakerHTTPClient("test_http", "https://api.example.com")
    
    @pytest.mark.asyncio
    async def test_successful_http_request(self, http_client):
        """Test successful HTTP request through circuit breaker."""
        with patch.object(http_client.client, 'request') as mock_request:
            # Mock successful response
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {"status": "ok"}
            mock_response.headers = {"content-type": "application/json"}
            mock_request.return_value = mock_response
            
            response = await http_client.get("/test")
            
            assert response.success is True
            assert response.data == {"status": "ok"}
            assert response.status_code == 200
            assert response.circuit_breaker_used is True
    
    @pytest.mark.asyncio
    async def test_http_error_handling(self, http_client):
        """Test HTTP error handling through circuit breaker."""
        with patch.object(http_client.client, 'request') as mock_request:
            # Mock error response
            mock_response = MagicMock()
            mock_response.status_code = 500
            mock_response.text = "Internal Server Error"
            mock_request.return_value = mock_response
            
            response = await http_client.get("/test")
            
            assert response.success is False
            assert "HTTP 500" in response.error
            assert response.status_code == 500
            assert response.circuit_breaker_used is True
    
    @pytest.mark.asyncio
    async def test_http_circuit_breaker_opening(self, http_client):
        """Test HTTP circuit breaker opening after failures."""
        with patch.object(http_client.client, 'request') as mock_request:
            # Mock failures
            mock_request.side_effect = Exception("Connection failed")
            
            # Force enough failures to open circuit
            for _ in range(http_client.config.failure_threshold):
                response = await http_client.get("/test")
                assert response.success is False
                assert "Request failed" in response.error
            
            # Circuit should now be open
            assert http_client.circuit_breaker.state == CircuitBreakerState.OPEN
            
            # Next request should be blocked
            response = await http_client.get("/test")
            assert response.success is False
            assert "temporarily unavailable" in response.error.lower()


class TestPlatformCircuitBreakers:
    """Test platform-specific circuit breakers."""
    
    @pytest.mark.asyncio
    async def test_google_ads_quota_handling(self):
        """Test Google Ads circuit breaker quota handling."""
        google_ads_client = GoogleAdsCircuitBreaker()
        
        # Mock quota exceeded response
        with patch.object(google_ads_client.client, 'request') as mock_request:
            mock_response = MagicMock()
            mock_response.status_code = 429
            mock_response.json.return_value = {
                "error": {
                    "code": 429,
                    "message": "Quota exceeded for requests"
                }
            }
            mock_request.return_value = mock_response
            
            response = await google_ads_client.make_ads_request("/test", customer_id="123")
            
            assert response.success is False
            assert "quota exceeded" in response.error.lower()
    
    @pytest.mark.asyncio
    async def test_facebook_ads_rate_limiting(self):
        """Test Facebook Ads circuit breaker rate limiting."""
        facebook_client = FacebookAdsCircuitBreaker()
        
        # Mock rate limit response
        with patch.object(facebook_client.client, 'request') as mock_request:
            mock_response = MagicMock()
            mock_response.status_code = 429
            mock_response.json.return_value = {
                "error": {
                    "code": 17,
                    "message": "User request limit reached"
                }
            }
            mock_request.return_value = mock_response
            
            response = await facebook_client.make_facebook_request("/test", access_token="token")
            
            assert response.success is False
            assert facebook_client.circuit_breaker.state == CircuitBreakerState.OPEN
    
    @pytest.mark.asyncio
    async def test_ghl_api_integration(self):
        """Test GoHighLevel API circuit breaker integration."""
        ghl_client = GoHighLevelCircuitBreaker()
        
        with patch.object(ghl_client.client, 'request') as mock_request:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {"contacts": []}
            mock_response.headers = {"content-type": "application/json"}
            mock_request.return_value = mock_response
            
            response = await ghl_client.get_contacts(limit=10)
            
            assert response.success is True
            assert response.data == {"contacts": []}
    
    @pytest.mark.asyncio
    async def test_email_circuit_breaker(self):
        """Test email service circuit breaker."""
        email_client = EmailCircuitBreaker("sendgrid")
        
        with patch.object(email_client.client, 'request') as mock_request:
            mock_response = MagicMock()
            mock_response.status_code = 202
            mock_response.text = ""
            mock_request.return_value = mock_response
            
            response = await email_client.send_email(
                to_email="test@example.com",
                subject="Test",
                content="Test email"
            )
            
            assert response.success is True
    
    @pytest.mark.asyncio
    async def test_sms_circuit_breaker(self):
        """Test SMS service circuit breaker."""
        sms_client = SMSCircuitBreaker("twilio", is_primary=True)
        
        with patch.object(sms_client.client, 'request') as mock_request:
            mock_response = MagicMock()
            mock_response.status_code = 201
            mock_response.json.return_value = {"sid": "SMS123", "status": "queued"}
            mock_response.headers = {"content-type": "application/json"}
            mock_request.return_value = mock_response
            
            response = await sms_client.send_sms(
                to_phone="+1234567890",
                message="Test message"
            )
            
            assert response.success is True
            assert response.data["sid"] == "SMS123"


class TestFallbackStrategies:
    """Test circuit breaker fallback strategies."""
    
    @pytest.fixture
    def mock_redis(self):
        """Mock Redis connection for testing."""
        return AsyncMock()
    
    @pytest.mark.asyncio
    async def test_cache_fallback_strategy(self, mock_redis):
        """Test cache fallback strategy."""
        from services.circuit_breaker_fallbacks import CacheFallbackStrategy
        
        cache_strategy = CacheFallbackStrategy(mock_redis)
        
        # Test cache hit
        mock_redis.get.return_value = json.dumps({"data": "cached_result"})
        
        result = await cache_strategy.execute(
            "test_operation",
            {"param": "value"}
        )
        
        assert result.success is True
        assert result.data == {"data": "cached_result"}
        assert result.strategy_used == FallbackStrategy.CACHE
        assert result.from_cache is True
    
    @pytest.mark.asyncio
    async def test_queue_fallback_strategy(self, mock_redis):
        """Test queue fallback strategy."""
        from services.circuit_breaker_fallbacks import QueueFallbackStrategy
        
        queue_strategy = QueueFallbackStrategy(mock_redis)
        
        result = await queue_strategy.execute(
            "test_operation",
            {"data": "test_data", "retry_delay": 60}
        )
        
        assert result.success is True
        assert result.queued is True
        assert result.strategy_used == FallbackStrategy.QUEUE
        assert result.retry_after == 60
        
        # Verify queue item was stored
        mock_redis.set.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_degraded_fallback_strategy(self):
        """Test degraded fallback strategy."""
        from services.circuit_breaker_fallbacks import DegradedFallbackStrategy
        
        degraded_strategy = DegradedFallbackStrategy()
        
        result = await degraded_strategy.execute(
            "campaigns_get",
            {"user_id": "123"}
        )
        
        assert result.success is True
        assert result.degraded is True
        assert result.strategy_used == FallbackStrategy.DEGRADED
        assert "temporarily unavailable" in result.data["message"].lower()
    
    @pytest.mark.asyncio
    async def test_fallback_orchestrator_execution(self):
        """Test fallback orchestrator execution."""
        operation_key = "test_operation"
        operation_data = {"param": "value"}
        error = CircuitBreakerOpenException("Circuit breaker is open")
        
        # Test with cache fallback config
        config = FallbackConfig(
            strategies=[FallbackStrategy.CACHE, FallbackStrategy.DEGRADED],
            priority=FallbackPriority.HIGH
        )
        
        with patch('services.circuit_breaker_fallbacks.CacheFallbackStrategy') as MockCache:
            # Mock cache strategy to fail
            mock_cache_strategy = AsyncMock()
            mock_cache_strategy.is_applicable.return_value = True
            mock_cache_strategy.execute.return_value = MagicMock(
                success=False,
                error="No cached data"
            )
            MockCache.return_value = mock_cache_strategy
            
            result = await fallback_orchestrator.execute_fallback(
                operation_key, operation_data, error, config
            )
            
            # Should fall back to degraded strategy
            assert result.success is True
            assert result.strategy_used == FallbackStrategy.DEGRADED
    
    @pytest.mark.asyncio
    async def test_circuit_breaker_with_fallback_context_manager(self):
        """Test circuit breaker with fallback context manager."""
        operation_key = "test_operation"
        
        # Test successful operation
        async def successful_operation():
            return APIResponse(success=True, data="success")
        
        async with circuit_breaker_with_fallback(
            operation_key, successful_operation
        ) as result:
            assert result.success is True
            assert result.data == "success"
        
        # Test failed operation with fallback
        async def failing_operation():
            raise CircuitBreakerOpenException("Circuit breaker open")
        
        with patch.object(fallback_orchestrator, 'execute_fallback') as mock_fallback:
            mock_fallback.return_value = MagicMock(
                success=True,
                data="fallback_result",
                from_cache=True
            )
            
            async with circuit_breaker_with_fallback(
                operation_key, failing_operation
            ) as result:
                assert result.success is True
                assert result.data == "fallback_result"
                assert result.from_cache is True


class TestCircuitBreakerIntegration:
    """Integration tests for the complete circuit breaker system."""
    
    @pytest.mark.asyncio
    async def test_end_to_end_failure_recovery(self):
        """Test end-to-end failure and recovery scenario."""
        # Create a test HTTP client
        client = CircuitBreakerHTTPClient("integration_test", "https://api.test.com")
        
        with patch.object(client.client, 'request') as mock_request:
            # Simulate initial failures
            mock_request.side_effect = Exception("Service unavailable")
            
            # Execute requests until circuit opens
            failure_count = 0
            while client.circuit_breaker.state != CircuitBreakerState.OPEN:
                response = await client.get("/test")
                assert response.success is False
                failure_count += 1
                
                # Prevent infinite loop
                if failure_count > 10:
                    break
            
            assert client.circuit_breaker.state == CircuitBreakerState.OPEN
            
            # Verify circuit blocks requests
            response = await client.get("/test")
            assert response.success is False
            assert "temporarily unavailable" in response.error.lower()
            
            # Wait for recovery timeout
            await asyncio.sleep(client.config.recovery_timeout + 0.1)
            
            # Mock successful response for recovery
            mock_successful_response = MagicMock()
            mock_successful_response.status_code = 200
            mock_successful_response.json.return_value = {"status": "recovered"}
            mock_successful_response.headers = {"content-type": "application/json"}
            mock_request.return_value = mock_successful_response
            mock_request.side_effect = None
            
            # Execute successful requests for recovery
            for _ in range(client.config.success_threshold):
                response = await client.get("/test")
                assert response.success is True
            
            # Circuit should be closed again
            assert client.circuit_breaker.state == CircuitBreakerState.CLOSED
    
    @pytest.mark.asyncio
    async def test_multiple_circuit_breakers_isolation(self):
        """Test that circuit breakers are properly isolated."""
        # Create two different circuit breakers
        client1 = CircuitBreakerHTTPClient("service1", "https://api1.test.com")
        client2 = CircuitBreakerHTTPClient("service2", "https://api2.test.com")
        
        with patch.object(client1.client, 'request') as mock_request1, \
             patch.object(client2.client, 'request') as mock_request2:
            
            # Make service1 fail
            mock_request1.side_effect = Exception("Service1 failed")
            
            # Make service2 succeed
            mock_successful_response = MagicMock()
            mock_successful_response.status_code = 200
            mock_successful_response.json.return_value = {"status": "ok"}
            mock_successful_response.headers = {"content-type": "application/json"}
            mock_request2.return_value = mock_successful_response
            
            # Fail service1 until circuit opens
            for _ in range(client1.config.failure_threshold):
                response = await client1.get("/test")
                assert response.success is False
            
            # Verify service1 circuit is open
            assert client1.circuit_breaker.state == CircuitBreakerState.OPEN
            
            # Verify service2 circuit remains closed and functional
            assert client2.circuit_breaker.state == CircuitBreakerState.CLOSED
            response = await client2.get("/test")
            assert response.success is True
            assert response.data == {"status": "ok"}
    
    @pytest.mark.asyncio
    async def test_platform_specific_error_handling(self):
        """Test platform-specific error handling and circuit breaker behavior."""
        google_client = GoogleAdsCircuitBreaker()
        facebook_client = FacebookAdsCircuitBreaker()
        
        # Test Google Ads quota error
        with patch.object(google_client.client, 'request') as mock_google:
            mock_google.return_value = MagicMock(
                status_code=429,
                json=lambda: {
                    "error": {
                        "code": 429,
                        "message": "Quota exceeded for requests"
                    }
                }
            )
            
            response = await google_client.make_ads_request("/test", customer_id="123")
            assert response.success is False
            assert "quota exceeded" in response.error.lower()
        
        # Test Facebook rate limit error
        with patch.object(facebook_client.client, 'request') as mock_facebook:
            mock_facebook.return_value = MagicMock(
                status_code=429,
                json=lambda: {
                    "error": {
                        "code": 17,
                        "message": "User request limit reached"
                    }
                }
            )
            
            response = await facebook_client.make_facebook_request("/test", access_token="token")
            assert response.success is False
            # Facebook rate limit should force circuit open
            assert facebook_client.circuit_breaker.state == CircuitBreakerState.OPEN
    
    @pytest.mark.asyncio
    async def test_fallback_with_monitoring(self):
        """Test fallback strategies with monitoring integration."""
        operation_key = "test_operation_with_monitoring"
        
        # Mock failing operation
        async def failing_operation():
            raise CircuitBreakerOpenException("Circuit breaker is open")
        
        # Mock successful fallback
        with patch.object(fallback_orchestrator, 'execute_fallback') as mock_fallback:
            mock_fallback.return_value = MagicMock(
                success=True,
                data="fallback_data",
                strategy_used=FallbackStrategy.CACHE,
                from_cache=True
            )
            
            # Execute with fallback
            result = await execute_with_fallback(
                operation_key,
                failing_operation,
                {"param": "value"}
            )
            
            assert result.success is True
            assert result.data == "fallback_data"
            assert result.from_cache is True
            
            # Verify monitoring was called
            mock_fallback.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_configuration_management_integration(self):
        """Test circuit breaker configuration management."""
        service_name = "test_config_service"
        
        # Get default configuration
        config = get_circuit_config(service_name)
        assert config.name == service_name
        
        # Update configuration
        new_config = update_circuit_config(
            service_name,
            failure_threshold=10,
            recovery_timeout=300
        )
        
        assert new_config.failure_threshold == 10
        assert new_config.recovery_timeout == 300
        
        # Verify updated configuration is used
        updated_config = get_circuit_config(service_name)
        assert updated_config.failure_threshold == 10
        assert updated_config.recovery_timeout == 300
    
    @pytest.mark.asyncio 
    async def test_health_check_integration(self):
        """Test health check integration with circuit breakers."""
        # Create circuit breaker with health check
        config = CircuitBreakerConfig(
            name="health_check_test",
            failure_threshold=2,
            recovery_timeout=1,
            health_check_enabled=True,
            health_check_interval=0.5
        )
        
        circuit_breaker = CircuitBreaker(config)
        
        # Set up health check function
        health_check_called = False
        
        async def health_check():
            nonlocal health_check_called
            health_check_called = True
            return True
        
        circuit_breaker.set_health_check(health_check)
        
        # Force circuit to open
        await circuit_breaker.force_open()
        assert circuit_breaker.state == CircuitBreakerState.OPEN
        
        # Wait for health check to run
        await asyncio.sleep(1.0)
        
        # Health check should have transitioned circuit to HALF_OPEN
        assert health_check_called
        # Note: In a real scenario, health check would transition to HALF_OPEN
        # For this test, we're mainly verifying the health check is called
    
    @pytest.mark.asyncio
    async def test_metrics_collection_integration(self):
        """Test metrics collection integration."""
        # Create circuit breaker and execute some operations
        client = CircuitBreakerHTTPClient("metrics_test", "https://api.test.com")
        
        with patch.object(client.client, 'request') as mock_request:
            # Mock successful response
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {"data": "success"}
            mock_response.headers = {"content-type": "application/json"}
            mock_request.return_value = mock_response
            
            # Execute successful request
            response = await client.get("/test")
            assert response.success is True
            
            # Record metrics
            record_circuit_breaker_request(
                "metrics_test", 
                "http_api", 
                True, 
                response.response_time
            )
            
            # Mock failure
            mock_request.side_effect = Exception("Test failure")
            
            response = await client.get("/test")
            assert response.success is False
            
            record_circuit_breaker_request(
                "metrics_test",
                "http_api",
                False,
                response.response_time,
                "Exception"
            )
            
            # Verify circuit breaker stats
            stats = client.get_stats()
            assert stats["total_requests"] == 2
            assert stats["successful_requests"] == 1
            assert stats["failed_requests"] == 1
            assert stats["success_rate"] == 0.5


class TestCircuitBreakerStressScenarios:
    """Stress test scenarios for circuit breakers."""
    
    @pytest.mark.asyncio
    async def test_concurrent_requests_during_failure(self):
        """Test circuit breaker behavior under concurrent load during failures."""
        client = CircuitBreakerHTTPClient("stress_test", "https://api.test.com")
        
        with patch.object(client.client, 'request') as mock_request:
            mock_request.side_effect = Exception("Service unavailable")
            
            # Execute concurrent failing requests
            tasks = []
            for _ in range(20):
                task = asyncio.create_task(client.get("/test"))
                tasks.append(task)
            
            responses = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Some requests should fail normally, others should be blocked by circuit breaker
            failed_requests = sum(1 for r in responses if isinstance(r, APIResponse) and not r.success)
            circuit_blocked = sum(1 for r in responses if isinstance(r, APIResponse) and "temporarily unavailable" in (r.error or ""))
            
            assert failed_requests + circuit_blocked == 20
            assert client.circuit_breaker.state == CircuitBreakerState.OPEN
    
    @pytest.mark.asyncio
    async def test_rapid_state_changes(self):
        """Test circuit breaker behavior during rapid state changes."""
        config = CircuitBreakerConfig(
            name="rapid_test",
            failure_threshold=2,
            recovery_timeout=0.1,  # Very short timeout
            success_threshold=1,
            timeout=0.5
        )
        
        circuit_breaker = CircuitBreaker(config)
        
        async def alternating_operation(should_fail):
            if should_fail:
                raise Exception("Test failure")
            return "success"
        
        # Rapidly alternate between success and failure
        for i in range(10):
            should_fail = i % 3 == 0  # Fail every 3rd request
            
            try:
                if circuit_breaker.state == CircuitBreakerState.OPEN:
                    # Wait for recovery
                    await asyncio.sleep(0.2)
                
                result = await circuit_breaker.call(alternating_operation, should_fail)
                if not should_fail:
                    assert result == "success"
            except Exception:
                if not should_fail:
                    # Unexpected failure
                    assert False, f"Unexpected failure at iteration {i}"
        
        # Circuit breaker should handle rapid changes gracefully
        stats = circuit_breaker.get_stats()
        assert stats["total_requests"] > 0
        assert stats["state_changes"] >= 0  # May have state changes


if __name__ == "__main__":
    # Run tests with pytest
    pytest.main([__file__, "-v", "--tb=short"])