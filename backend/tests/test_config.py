"""
Test Configuration and Fixtures
Shared test configuration for all test modules
"""

import os
import asyncio
from typing import AsyncGenerator, Generator
import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool
from fastapi.testclient import TestClient

from main import app
from core.database import Base, get_db
from core.config import settings
from models.user import User
from models.workspace import Workspace
from core.security import get_password_hash, create_access_token


# Test database URL
TEST_DATABASE_URL = settings.DATABASE_URL.replace(
    "hodos_marketing", "hodos_marketing_test"
)

# Create test engine
test_engine = create_async_engine(
    TEST_DATABASE_URL,
    poolclass=NullPool,
    echo=False
)

# Create test session
TestSessionLocal = sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False
)


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Create a test database session."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    async with TestSessionLocal() as session:
        yield session
        await session.rollback()
    
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Create a test client with database override."""
    
    async def override_get_db():
        yield db_session
    
    app.dependency_overrides[get_db] = override_get_db
    
    async with AsyncClient(app=app, base_url="http://test") as test_client:
        yield test_client
    
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def test_user(db_session: AsyncSession) -> User:
    """Create a test user."""
    user = User(
        email="test@hodos.marketing",
        username="testuser",
        full_name="Test User",
        hashed_password=get_password_hash("testpassword123"),
        is_active=True,
        is_verified=True
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def test_workspace(db_session: AsyncSession, test_user: User) -> Workspace:
    """Create a test workspace."""
    workspace = Workspace(
        name="Test Workspace",
        owner_id=test_user.id,
        settings={
            "industry": "technology",
            "target_audience": "B2B SaaS companies"
        }
    )
    db_session.add(workspace)
    await db_session.commit()
    await db_session.refresh(workspace)
    
    # Set as active workspace
    test_user.active_workspace_id = workspace.id
    await db_session.commit()
    
    return workspace


@pytest_asyncio.fixture
async def auth_headers(test_user: User) -> dict:
    """Generate authentication headers for test user."""
    access_token = create_access_token(
        data={"sub": test_user.email, "user_id": str(test_user.id)}
    )
    return {"Authorization": f"Bearer {access_token}"}


@pytest_asyncio.fixture
async def authenticated_client(
    client: AsyncClient,
    auth_headers: dict
) -> AsyncClient:
    """Create an authenticated test client."""
    client.headers.update(auth_headers)
    return client


# Test data fixtures
@pytest.fixture
def sample_campaign_data():
    """Sample campaign data for testing."""
    return {
        "name": "Test Campaign",
        "type": "multi_channel",
        "objective": "conversions",
        "budget": 1000.0,
        "start_date": "2025-01-15T00:00:00Z",
        "end_date": "2025-02-15T00:00:00Z",
        "target_audience": {
            "age_range": "25-54",
            "interests": ["technology", "business"],
            "locations": ["United States"]
        }
    }


@pytest.fixture
def sample_youtube_campaign_data():
    """Sample YouTube campaign data for testing."""
    return {
        "customer_id": "1234567890",
        "name": "Test YouTube Campaign",
        "video_type": "skippable_instream",
        "daily_budget": 100.0,
        "bidding_strategy": "target_cpa",
        "target_cpa": 10.0,
        "start_date": "2025-01-15T00:00:00Z",
        "include_display_network": True,
        "targeting": {
            "demographics": {
                "age_ranges": ["25-34", "35-44"],
                "genders": ["male", "female"]
            },
            "interests": {
                "affinity_audiences": ["technology_enthusiasts"]
            }
        }
    }


@pytest.fixture
def sample_ghl_campaign_data():
    """Sample GoHighLevel campaign data for testing."""
    return {
        "name": "Test GHL Campaign",
        "message": "Test Subject\nHello {{first_name}}, this is a test email campaign.",
        "tags": ["test", "email"],
        "segment_filters": {
            "from_email": "test@hodos.marketing",
            "reply_to": "replies@hodos.marketing"
        },
        "schedule_time": "2025-01-20T10:00:00Z"
    }


@pytest.fixture
def mock_openai_response():
    """Mock OpenAI API response."""
    return {
        "choices": [{
            "message": {
                "content": '{"headlines": ["Test Headline 1", "Test Headline 2"], "descriptions": ["Test description for the campaign"], "ctas": ["Learn More", "Get Started"]}'
            }
        }]
    }


@pytest.fixture
def mock_google_ads_response():
    """Mock Google Ads API response."""
    return {
        "results": [{
            "resource_name": "customers/1234567890/campaigns/9876543210",
            "campaign": {
                "id": "9876543210",
                "name": "Test YouTube Campaign",
                "status": "ENABLED"
            }
        }]
    }


# Utility functions for testing
async def create_test_campaign(
    db_session: AsyncSession,
    workspace: Workspace,
    **kwargs
) -> "Campaign":
    """Create a test campaign."""
    from models.campaign import Campaign, CampaignStatus, CampaignType
    
    campaign = Campaign(
        workspace_id=workspace.id,
        name=kwargs.get("name", "Test Campaign"),
        type=kwargs.get("type", CampaignType.MULTI_CHANNEL),
        status=kwargs.get("status", CampaignStatus.DRAFT),
        budget=kwargs.get("budget", 1000.0),
        settings=kwargs.get("settings", {})
    )
    db_session.add(campaign)
    await db_session.commit()
    await db_session.refresh(campaign)
    return campaign


async def create_test_integration(
    db_session: AsyncSession,
    workspace: Workspace,
    integration_type: str,
    **kwargs
) -> "Integration":
    """Create a test integration."""
    from models.integrations import Integration, IntegrationStatus
    
    integration = Integration(
        workspace_id=workspace.id,
        type=integration_type,
        name=kwargs.get("name", f"Test {integration_type} Integration"),
        status=kwargs.get("status", IntegrationStatus.ACTIVE),
        config=kwargs.get("config", {}),
        credentials=kwargs.get("credentials", {})
    )
    db_session.add(integration)
    await db_session.commit()
    await db_session.refresh(integration)
    return integration


# Mock external services
class MockExternalServices:
    """Mock external API calls for testing."""
    
    @staticmethod
    async def mock_openai_call(*args, **kwargs):
        """Mock OpenAI API call."""
        return {
            "choices": [{
                "message": {
                    "content": '{"content": "Generated test content"}'
                }
            }]
        }
    
    @staticmethod
    async def mock_stripe_call(*args, **kwargs):
        """Mock Stripe API call."""
        return {
            "id": "sub_test_123",
            "status": "active",
            "current_period_end": 1234567890
        }
    
    @staticmethod
    async def mock_google_ads_call(*args, **kwargs):
        """Mock Google Ads API call."""
        return {
            "campaign_id": "test_campaign_123",
            "status": "created"
        }


# Test environment setup
def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line(
        "markers", "unit: mark test as a unit test"
    )
    config.addinivalue_line(
        "markers", "integration: mark test as an integration test"
    )
    config.addinivalue_line(
        "markers", "e2e: mark test as an end-to-end test"
    )
    config.addinivalue_line(
        "markers", "slow: mark test as slow running"
    )