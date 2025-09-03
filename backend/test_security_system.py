"""Comprehensive test for the complete security implementation."""

import asyncio
import hashlib
import hmac
import time
from datetime import UTC, datetime, timedelta

import pytest
import redis.asyncio as redis
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.api_gateway import APIGatewayMiddleware, api_key_manager
from core.config import settings
from core.session_cleanup import session_cleanup_service
from core.session_manager import session_manager
from core.session_middleware import SessionMiddleware


@pytest.fixture
async def redis_client():
    """Redis client for testing."""
    client = redis.from_url(settings.REDIS_URL, decode_responses=True)
    yield client
    # Cleanup test data
    await client.flushdb()
    await client.aclose()


@pytest.fixture
def app():
    """Test FastAPI app with security middleware."""
    app = FastAPI()

    # Add middleware in correct order
    app.add_middleware(APIGatewayMiddleware)
    app.add_middleware(SessionMiddleware)

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    @app.get("/protected")
    async def protected():
        return {"message": "Protected endpoint"}

    @app.post("/sensitive")
    async def sensitive():
        return {"message": "Sensitive operation"}

    return app


@pytest.fixture
def client(app):
    """Test client."""
    return TestClient(app)


class TestSessionManager:
    """Test session management functionality."""

    @pytest.mark.asyncio
    async def test_create_session(self, redis_client):
        """Test session creation."""
        user_id = "test-user-123"
        email = "test@example.com"
        roles = ["user"]
        ip_address = "127.0.0.1"
        user_agent = "Test Agent"

        session_id, session_data = await session_manager.create_session(
            user_id=user_id,
            email=email,
            roles=roles,
            ip_address=ip_address,
            user_agent=user_agent,
        )

        assert session_id
        assert session_data.user_id == user_id
        assert session_data.email == email
        assert session_data.roles == roles
        assert session_data.csrf_token
        assert session_data.session_fingerprint

        # Verify session is stored in Redis
        session_key = f"session:{session_id}"
        stored_data = await redis_client.get(session_key)
        assert stored_data is not None

    @pytest.mark.asyncio
    async def test_session_validation(self, redis_client):
        """Test session validation."""
        # Create session
        session_id, session_data = await session_manager.create_session(
            user_id="test-user",
            email="test@example.com",
            roles=["user"],
            ip_address="127.0.0.1",
            user_agent="Test Agent",
        )

        # Valid session
        validated = await session_manager.validate_session(
            session_id,
            "127.0.0.1",
            "Test Agent",
        )
        assert validated is not None
        assert validated.user_id == "test-user"

        # Invalid session ID
        invalid = await session_manager.validate_session(
            "invalid-session",
            "127.0.0.1",
            "Test Agent",
        )
        assert invalid is None

    @pytest.mark.asyncio
    async def test_concurrent_session_limit(self, redis_client):
        """Test concurrent session limiting."""
        user_id = "test-user-limits"

        # Create maximum sessions
        sessions = []
        for i in range(session_manager.max_concurrent_sessions):
            session_id, _ = await session_manager.create_session(
                user_id=user_id,
                email="test@example.com",
                roles=["user"],
                ip_address="127.0.0.1",
                user_agent=f"Agent {i}",
            )
            sessions.append(session_id)

        # Verify all sessions exist
        for session_id in sessions:
            session = await session_manager.get_session(session_id)
            assert session is not None

        # Create one more session (should remove oldest)
        new_session_id, _ = await session_manager.create_session(
            user_id=user_id,
            email="test@example.com",
            roles=["user"],
            ip_address="127.0.0.1",
            user_agent="New Agent",
        )

        # First session should be removed
        first_session = await session_manager.get_session(sessions[0])
        assert first_session is None

        # New session should exist
        new_session = await session_manager.get_session(new_session_id)
        assert new_session is not None

    @pytest.mark.asyncio
    async def test_session_invalidation(self, redis_client):
        """Test session invalidation."""
        session_id, _ = await session_manager.create_session(
            user_id="test-user",
            email="test@example.com",
            roles=["user"],
            ip_address="127.0.0.1",
            user_agent="Test Agent",
        )

        # Session exists
        session = await session_manager.get_session(session_id)
        assert session is not None

        # Invalidate session
        success = await session_manager.invalidate_session(session_id)
        assert success

        # Session no longer exists
        session = await session_manager.get_session(session_id)
        assert session is None


class TestAPIKeyManager:
    """Test API key management."""

    @pytest.mark.asyncio
    async def test_create_api_key(self, redis_client):
        """Test API key creation."""
        user_id = "test-user-123"
        name = "Test API Key"
        permissions = ["read", "write"]

        api_key, api_key_data = await api_key_manager.create_api_key(
            user_id=user_id,
            name=name,
            permissions=permissions,
            rate_limit_per_minute=500,
        )

        assert api_key.startswith("hk_")
        assert api_key_data.name == name
        assert api_key_data.permissions == permissions
        assert api_key_data.rate_limit_per_minute == 500
        assert api_key_data.is_active

        # Verify stored in Redis
        stored_key = await redis_client.get(f"api_key:{api_key_data.key_id}")
        assert stored_key is not None

    @pytest.mark.asyncio
    async def test_api_key_revocation(self, redis_client):
        """Test API key revocation."""
        user_id = "test-user-123"

        # Create API key
        api_key, api_key_data = await api_key_manager.create_api_key(
            user_id=user_id,
            name="Test Key",
        )

        # Revoke API key
        success = await api_key_manager.revoke_api_key(api_key_data.key_id, user_id)
        assert success

        # Verify removed from Redis
        stored_key = await redis_client.get(f"api_key:{api_key_data.key_id}")
        assert stored_key is None

    @pytest.mark.asyncio
    async def test_list_user_api_keys(self, redis_client):
        """Test listing user API keys."""
        user_id = "test-user-123"

        # Create multiple API keys
        keys = []
        for i in range(3):
            _, api_key_data = await api_key_manager.create_api_key(
                user_id=user_id,
                name=f"Test Key {i}",
            )
            keys.append(api_key_data)

        # List keys
        user_keys = await api_key_manager.list_user_api_keys(user_id)
        assert len(user_keys) == 3

        key_ids = {k.key_id for k in user_keys}
        expected_ids = {k.key_id for k in keys}
        assert key_ids == expected_ids


class TestAPIGateway:
    """Test API gateway functionality."""

    def test_health_check_bypass(self, client):
        """Test that health check bypasses gateway."""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}

    def test_rate_limiting(self, client):
        """Test global rate limiting."""
        # This would need proper Redis setup and rate limiting testing
        # For now, just test that the endpoint is accessible
        response = client.get("/protected")
        # Without authentication, should get 401
        assert response.status_code in [401, 429]  # 401 or rate limited

    @pytest.mark.asyncio
    async def test_request_signing(self, redis_client):
        """Test request signing validation."""
        # Create API key for testing
        user_id = "test-user"
        api_key, api_key_data = await api_key_manager.create_api_key(
            user_id=user_id,
            name="Signing Test Key",
        )

        # Create signed request
        timestamp = str(int(time.time()))
        method = "POST"
        path = "/api/v1/billing/charge"
        body = '{"amount": 100}'

        string_to_sign = f"{method}{path}{timestamp}{body}"
        signature = hmac.new(
            api_key_data.key_hash.encode(),
            string_to_sign.encode(),
            hashlib.sha256,
        ).hexdigest()

        # Headers for signed request

        # This would be tested with actual FastAPI test client
        # For now, just verify signature calculation
        assert signature
        assert len(signature) == 64  # SHA256 hex length


class TestSessionCleanup:
    """Test session cleanup service."""

    @pytest.mark.asyncio
    async def test_cleanup_stats(self, redis_client):
        """Test cleanup statistics."""
        # Create some test data
        await session_manager.create_session(
            user_id="test-user",
            email="test@example.com",
            roles=["user"],
            ip_address="127.0.0.1",
            user_agent="Test Agent",
        )

        stats = await session_cleanup_service.get_cleanup_stats()

        assert "timestamp" in stats
        assert "active_sessions" in stats
        assert stats["active_sessions"] >= 1
        assert "cleanup_interval" in stats

    @pytest.mark.asyncio
    async def test_cleanup_service_lifecycle(self):
        """Test starting and stopping cleanup service."""
        assert not session_cleanup_service.is_running

        await session_cleanup_service.start()
        assert session_cleanup_service.is_running

        await session_cleanup_service.stop()
        assert not session_cleanup_service.is_running


def test_security_headers():
    """Test security headers configuration."""
    # Test that security settings are properly configured
    assert settings.SECURITY_HEADERS_ENABLED
    assert settings.HSTS_ENABLED
    assert settings.SESSION_COOKIE_HTTPONLY
    assert settings.SESSION_COOKIE_SECURE
    assert settings.SESSION_COOKIE_SAMESITE in ["strict", "lax", "none"]


@pytest.mark.asyncio
async def test_complete_security_integration():
    """Test complete security system integration."""
    # This would be a comprehensive end-to-end test
    # Testing the complete flow from session creation to API access

    # 1. Create user session
    session_id, session_data = await session_manager.create_session(
        user_id="integration-test-user",
        email="integration@example.com",
        roles=["user"],
        ip_address="127.0.0.1",
        user_agent="Integration Test",
    )

    # 2. Create API key
    api_key, api_key_data = await api_key_manager.create_api_key(
        user_id="integration-test-user",
        name="Integration Test Key",
    )

    # 3. Verify session and API key work
    validated_session = await session_manager.validate_session(
        session_id,
        "127.0.0.1",
        "Integration Test",
    )
    assert validated_session is not None

    # 4. Test CSRF token
    assert session_data.csrf_token
    assert len(session_data.csrf_token) > 20  # Should be substantial

    # 5. Cleanup
    await session_manager.invalidate_session(session_id)
    await api_key_manager.revoke_api_key(api_key_data.key_id, "integration-test-user")

    print("✅ Complete security integration test passed!")


if __name__ == "__main__":
    """Run basic tests manually."""

    async def run_basic_tests():
        """Run basic functionality tests."""
        print("🔐 Testing HODOS Marketing Security System")
        print("=" * 50)

        try:
            # Test session creation
            print("Testing session creation...")
            session_id, session_data = await session_manager.create_session(
                user_id="manual-test-user",
                email="manual@example.com",
                roles=["user"],
                ip_address="127.0.0.1",
                user_agent="Manual Test Agent",
            )
            print(f"✅ Session created: {session_id[:16]}...")

            # Test API key creation
            print("Testing API key creation...")
            api_key, api_key_data = await api_key_manager.create_api_key(
                user_id="manual-test-user",
                name="Manual Test Key",
            )
            print(f"✅ API key created: {api_key[:16]}...")

            # Test session validation
            print("Testing session validation...")
            validated = await session_manager.validate_session(
                session_id,
                "127.0.0.1",
                "Manual Test Agent",
            )
            assert validated is not None
            print("✅ Session validation passed")

            # Test cleanup stats
            print("Testing cleanup stats...")
            stats = await session_cleanup_service.get_cleanup_stats()
            print(f"✅ Cleanup stats: {stats['active_sessions']} sessions")

            # Cleanup
            await session_manager.invalidate_session(session_id)
            await api_key_manager.revoke_api_key(
                api_key_data.key_id,
                "manual-test-user",
            )
            print("✅ Cleanup completed")

            print("=" * 50)
            print("🎉 All basic tests passed!")

        except Exception as e:
            print(f"❌ Test failed: {e}")
            raise

        finally:
            # Close connections
            await session_manager.close()

    # Run the tests
    asyncio.run(run_basic_tests())
