import asyncio
from collections.abc import AsyncGenerator
from datetime import datetime, timedelta
from typing import Dict, Any, List
import json

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from unittest.mock import Mock, AsyncMock, patch

from api.auth import get_password_hash
from core.database import Base, get_db
from main import app
from models import User
from models.workspace import Workspace
from models.campaign import Campaign

# Test database URL
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

# Mock responses for external services
MOCK_PLATFORM_RESPONSES = {
    "facebook": {
        "verify": {"status": "connected", "account_id": "fb_12345"},
        "metrics": {"impressions": 10000, "clicks": 350, "spend": 125.50}
    },
    "google": {
        "verify": {"status": "connected", "account_id": "google_12345"},
        "metrics": {"impressions": 15000, "clicks": 450, "spend": 200.75}
    }
}

@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture(scope="session")
async def engine():
    """Create a test database engine."""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        echo=False,
        future=True,
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    await engine.dispose()

@pytest.fixture
async def db_session(engine) -> AsyncGenerator[AsyncSession, None]:
    """Create a test database session."""
    async_session_maker = sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async with async_session_maker() as session:
        yield session
        await session.rollback()

@pytest.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Create a test client with database override."""
    async def get_test_db():
        yield db_session

    app.dependency_overrides[get_db] = get_test_db

    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()

@pytest.fixture
async def test_user(db_session: AsyncSession):
    """Create a test user."""
    user = User(
        email="test@example.com",
        password_hash=get_password_hash("testpassword"),
        full_name="Test User",
        is_active=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user

@pytest.fixture
async def auth_headers(client: AsyncClient, test_user):
    """Get authentication headers for test user."""
    response = await client.post(
        "/api/v1/auth/token",
        data={
            "username": test_user.email,
            "password": "testpassword",
        },
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def admin_user(db_session: AsyncSession):
    """Create an admin test user."""
    user = User(
        email="admin@example.com",
        password_hash=get_password_hash("adminpassword"),
        full_name="Admin User",
        is_active=True,
        is_superuser=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.fixture
async def admin_headers(client: AsyncClient, admin_user):
    """Get authentication headers for admin user."""
    response = await client.post(
        "/api/v1/auth/token",
        data={
            "username": admin_user.email,
            "password": "adminpassword",
        },
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def mock_platform_service():
    """Mock platform service for testing."""
    with patch("services.platform_service.PlatformService") as mock:
        service = AsyncMock()
        service.verify_credentials.return_value = {"status": "connected"}
        service.sync_data.return_value = {"synced": True}
        mock.return_value = service
        yield service


@pytest.fixture
def mock_ai_service():
    """Mock AI service for testing."""
    with patch("services.ai_service.AIService") as mock:
        service = AsyncMock()
        service.generate_content.return_value = {
            "content": "Generated content",
            "metadata": {"score": 0.85}
        }
        mock.return_value = service
        yield service


@pytest.fixture
def mock_analytics_service():
    """Mock analytics service for testing."""
    with patch("services.analytics_service.AnalyticsService") as mock:
        service = AsyncMock()
        service.get_metrics.return_value = {
            "impressions": 10000,
            "clicks": 500,
            "conversions": 50
        }
        mock.return_value = service
        yield service


@pytest.fixture
async def test_workspace(db_session: AsyncSession, test_user: User) -> Workspace:
    """Create a test workspace."""
    workspace = Workspace(
        name="Test Workspace",
        owner_id=test_user.id,
        settings={"currency": "USD", "timezone": "UTC"},
        created_by_id=test_user.id
    )
    db_session.add(workspace)
    await db_session.commit()
    await db_session.refresh(workspace)
    return workspace


@pytest.fixture
async def test_campaign(db_session: AsyncSession, test_workspace: Workspace) -> Campaign:
    """Create a test campaign."""
    campaign = Campaign(
        name="Test Campaign",
        workspace_id=test_workspace.id,
        platforms=["facebook", "google"],
        status="draft",
        budget={"total": 10000, "daily": 500, "currency": "USD"},
        schedule={
            "start_date": datetime.utcnow().isoformat(),
            "end_date": (datetime.utcnow() + timedelta(days=30)).isoformat()
        },
        created_by_id=test_workspace.owner_id
    )
    db_session.add(campaign)
    await db_session.commit()
    await db_session.refresh(campaign)
    return campaign


@pytest.fixture
def mock_stripe():
    """Mock Stripe for billing tests."""
    with patch("stripe.Customer") as mock_customer, \
         patch("stripe.PaymentMethod") as mock_payment, \
         patch("stripe.Subscription") as mock_subscription:
        
        # Mock customer creation
        mock_customer.create.return_value = Mock(id="cus_test123")
        
        # Mock payment method
        mock_payment.attach.return_value = Mock(id="pm_test123")
        
        # Mock subscription
        mock_subscription.create.return_value = Mock(
            id="sub_test123",
            status="active",
            current_period_start=int(datetime.utcnow().timestamp()),
            current_period_end=int((datetime.utcnow() + timedelta(days=30)).timestamp())
        )
        
        yield {
            "customer": mock_customer,
            "payment_method": mock_payment,
            "subscription": mock_subscription
        }


@pytest.fixture
def rate_limit_override():
    """Override rate limiting for tests."""
    app.dependency_overrides["rate_limiter"] = lambda: Mock(return_value=True)
    yield
    app.dependency_overrides.pop("rate_limiter", None)


@pytest.fixture
async def clear_cache():
    """Clear any caches before/after tests."""
    # Clear before test
    from core.cache import cache
    await cache.clear()
    
    yield
    
    # Clear after test
    await cache.clear()


@pytest.fixture
async def multiple_workspaces(db_session: AsyncSession, test_user: User) -> List[Workspace]:
    """Create multiple test workspaces."""
    workspaces = []
    for i in range(3):
        workspace = Workspace(
            name=f"Test Workspace {i}",
            owner_id=test_user.id,
            settings={"currency": "USD", "timezone": "UTC"},
            created_by_id=test_user.id
        )
        db_session.add(workspace)
        workspaces.append(workspace)
    
    await db_session.commit()
    for ws in workspaces:
        await db_session.refresh(ws)
    
    return workspaces


@pytest.fixture
async def test_data_manager(db_session: AsyncSession):
    """Provide test data manager for resource cleanup."""
    from tests.test_utils import TestDataManager
    manager = TestDataManager(db_session)
    yield manager
    await manager.cleanup()


@pytest.fixture
def performance_timer():
    """Provide performance timer utility."""
    from tests.test_utils import PerformanceTimer
    return PerformanceTimer


@pytest.fixture
async def api_load_tester(client: AsyncClient):
    """Provide API load testing utility."""
    from tests.test_utils import APILoadTester
    return APILoadTester(client)


@pytest.fixture
def validation_helper():
    """Provide validation test helper."""
    from tests.test_validation_helpers import ValidationTestHelper
    return ValidationTestHelper()


@pytest.fixture
def security_helper():
    """Provide security test helper."""
    from tests.test_validation_helpers import SecurityTestHelper
    return SecurityTestHelper()


@pytest.fixture
async def test_data_generator():
    """Provide advanced data generation utilities."""
    from tests.test_utils import DataGenerator
    return DataGenerator()


@pytest.fixture
async def mock_external_apis():
    """Mock all external API calls."""
    with patch("httpx.AsyncClient.get") as mock_get, \
         patch("httpx.AsyncClient.post") as mock_post:
        
        # Configure default responses
        mock_get.return_value = AsyncMock(
            status_code=200,
            json=lambda: {"status": "ok"}
        )
        mock_post.return_value = AsyncMock(
            status_code=200,
            json=lambda: {"status": "ok"}
        )
        
        yield {
            "get": mock_get,
            "post": mock_post
        }


@pytest.fixture
async def performance_monitor():
    """Monitor performance during tests."""
    import time
    start_time = time.time()
    memory_start = 0  # Would use psutil in real implementation
    
    yield {
        "start_time": start_time,
        "memory_start": memory_start
    }
    
    end_time = time.time()
    duration = end_time - start_time
    
    if duration > 5.0:  # Log slow tests
        print(f"\n⚠️  Slow test detected: {duration:.2f}s")


@pytest.fixture
async def test_campaigns(db_session: AsyncSession, test_workspace: Workspace) -> List[Campaign]:
    """Create multiple test campaigns with different statuses."""
    campaigns = []
    statuses = ["draft", "active", "paused", "completed"]
    
    for i, status in enumerate(statuses):
        campaign = Campaign(
            name=f"Test Campaign {status}",
            workspace_id=test_workspace.id,
            platforms=["facebook", "google"],
            status=status,
            budget={"total": 10000 + (i * 1000), "daily": 500, "currency": "USD"},
            created_by_id=test_workspace.owner_id
        )
        db_session.add(campaign)
        campaigns.append(campaign)
    
    await db_session.commit()
    for campaign in campaigns:
        await db_session.refresh(campaign)
    
    return campaigns


@pytest.fixture
async def mock_ml_models():
    """Mock machine learning models for testing."""
    with patch("services.ml_service.MLService") as mock:
        service = AsyncMock()
        service.predict_performance.return_value = {
            "predicted_ctr": 0.045,
            "predicted_conversions": 150,
            "confidence": 0.85
        }
        service.optimize_budget.return_value = {
            "recommended_daily": 650,
            "recommended_total": 15000,
            "expected_roas": 3.5
        }
        mock.return_value = service
        yield service


@pytest.fixture
def mock_webhook_server():
    """Mock webhook server for testing webhook deliveries."""
    webhook_calls = []
    
    async def webhook_handler(request):
        webhook_calls.append({
            "headers": dict(request.headers),
            "body": await request.json(),
            "timestamp": datetime.utcnow().isoformat()
        })
        return {"status": "received"}
    
    with patch("httpx.AsyncClient.post", side_effect=webhook_handler) as mock:
        yield {
            "calls": webhook_calls,
            "mock": mock
        }


@pytest.fixture
def mock_email_service():
    """Mock email service for testing."""
    with patch("services.email_service.EmailService") as mock:
        service = AsyncMock()
        service.send_email.return_value = {
            "message_id": "test_message_123",
            "status": "sent"
        }
        service.send_bulk_emails.return_value = {
            "sent": 100,
            "failed": 0
        }
        mock.return_value = service
        yield service


@pytest.fixture
def mock_redis():
    """Mock Redis for testing."""
    with patch("redis.asyncio.Redis") as mock:
        redis_mock = AsyncMock()
        redis_mock.get.return_value = None
        redis_mock.set.return_value = True
        redis_mock.delete.return_value = 1
        redis_mock.incr.return_value = 1
        mock.from_url.return_value = redis_mock
        yield redis_mock


@pytest.fixture
async def authenticated_clients(db_session: AsyncSession, client: AsyncClient) -> Dict[str, Dict[str, Any]]:
    """Create multiple authenticated test users with different roles."""
    users = {
        "admin": {
            "email": "admin@test.com",
            "password": "AdminPass123!",
            "is_superuser": True
        },
        "user": {
            "email": "user@test.com",
            "password": "UserPass123!",
            "is_superuser": False
        },
        "readonly": {
            "email": "readonly@test.com",
            "password": "ReadOnly123!",
            "is_superuser": False,
            "permissions": ["read"]
        }
    }
    
    authenticated = {}
    
    for role, user_data in users.items():
        # Create user
        user = User(
            email=user_data["email"],
            password_hash=get_password_hash(user_data["password"]),
            full_name=f"{role.title()} User",
            is_active=True,
            is_superuser=user_data.get("is_superuser", False)
        )
        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(user)
        
        # Get auth token
        response = await client.post(
            "/api/v1/auth/token",
            data={
                "username": user_data["email"],
                "password": user_data["password"]
            }
        )
        token = response.json()["access_token"]
        
        authenticated[role] = {
            "user": user,
            "headers": {"Authorization": f"Bearer {token}"},
            "token": token
        }
    
    return authenticated


# Pytest configuration
def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line(
        "markers", "slow: marks tests as slow (deselect with '-m \"not slow\"')"
    )
    config.addinivalue_line(
        "markers", "integration: marks tests as integration tests"
    )
    config.addinivalue_line(
        "markers", "unit: marks tests as unit tests"
    )
    config.addinivalue_line(
        "markers", "performance: marks tests as performance tests"
    )
    config.addinivalue_line(
        "markers", "security: marks tests as security tests"
    )
    config.addinivalue_line(
        "markers", "external: marks tests that require external services"
    )
