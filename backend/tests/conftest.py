"""
Simplified pytest configuration for basic testing.
This file provides basic fixtures without complex dependencies.
"""

import asyncio
import pytest
from typing import Dict, Any, List
from unittest.mock import Mock, AsyncMock
import tempfile
import os


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def mock_database():
    """Mock database connection for testing."""
    db_mock = AsyncMock()
    db_mock.execute.return_value = Mock(fetchall=Mock(return_value=[]))
    db_mock.commit.return_value = None
    db_mock.rollback.return_value = None
    return db_mock


@pytest.fixture
def sample_user_data():
    """Sample user data for testing."""
    return {
        "id": 1,
        "email": "test@example.com",
        "full_name": "Test User",
        "is_active": True,
        "is_superuser": False,
        "created_at": "2024-01-01T00:00:00Z"
    }


@pytest.fixture
def sample_campaign_data():
    """Sample campaign data for testing."""
    return {
        "id": 1,
        "name": "Test Campaign",
        "status": "active",
        "budget": {"total": 10000, "daily": 500, "currency": "USD"},
        "platforms": ["facebook", "google"],
        "created_at": "2024-01-01T00:00:00Z"
    }


@pytest.fixture
def mock_api_client():
    """Mock API client for external service testing."""
    client = AsyncMock()
    client.get.return_value = Mock(
        status_code=200,
        json=Mock(return_value={"status": "success", "data": {}})
    )
    client.post.return_value = Mock(
        status_code=201,
        json=Mock(return_value={"status": "created", "id": 123})
    )
    return client


@pytest.fixture
def mock_platform_responses():
    """Mock responses from advertising platforms."""
    return {
        "facebook": {
            "account_info": {
                "id": "fb_123",
                "name": "Test Facebook Account",
                "status": "active"
            },
            "metrics": {
                "impressions": 10000,
                "clicks": 500,
                "spend": 250.75,
                "conversions": 25
            }
        },
        "google": {
            "account_info": {
                "id": "google_456", 
                "name": "Test Google Ads Account",
                "status": "enabled"
            },
            "metrics": {
                "impressions": 15000,
                "clicks": 750,
                "spend": 375.50,
                "conversions": 45
            }
        }
    }


@pytest.fixture
def temp_directory():
    """Provide a temporary directory for file operations."""
    with tempfile.TemporaryDirectory() as temp_dir:
        yield temp_dir


@pytest.fixture
def mock_config():
    """Mock configuration settings."""
    return {
        "database_url": "sqlite:///:memory:",
        "redis_url": "redis://localhost:6379",
        "secret_key": "test-secret-key",
        "debug": True,
        "environment": "test"
    }


@pytest.fixture
async def async_mock_service():
    """Async mock service for testing."""
    service = AsyncMock()
    service.process_data.return_value = {"processed": True, "result": "success"}
    service.validate_input.return_value = True
    service.save_result.return_value = {"id": 1, "status": "saved"}
    return service


@pytest.fixture
def performance_timer():
    """Simple performance timer for testing."""
    import time
    
    class Timer:
        def __init__(self):
            self.start_time = None
            self.end_time = None
        
        def start(self):
            self.start_time = time.time()
        
        def stop(self):
            self.end_time = time.time()
        
        @property
        def elapsed(self):
            if self.start_time and self.end_time:
                return self.end_time - self.start_time
            return None
    
    return Timer()


@pytest.fixture
def mock_email_service():
    """Mock email service for testing."""
    email_service = Mock()
    email_service.send_email.return_value = {
        "message_id": "test_msg_123",
        "status": "sent",
        "recipient": "test@example.com"
    }
    email_service.send_bulk_emails.return_value = {
        "sent": 100,
        "failed": 0,
        "total": 100
    }
    return email_service


@pytest.fixture
def sample_analytics_data():
    """Sample analytics data for testing."""
    return {
        "campaigns": [
            {
                "id": 1,
                "name": "Campaign 1",
                "impressions": 10000,
                "clicks": 500,
                "conversions": 25,
                "spend": 250.00
            },
            {
                "id": 2,
                "name": "Campaign 2", 
                "impressions": 8000,
                "clicks": 400,
                "conversions": 20,
                "spend": 200.00
            }
        ],
        "totals": {
            "impressions": 18000,
            "clicks": 900,
            "conversions": 45,
            "spend": 450.00,
            "ctr": 0.05,
            "conversion_rate": 0.05
        }
    }


@pytest.fixture
def validation_helper():
    """Helper for validation testing."""
    class ValidationHelper:
        @staticmethod
        def is_valid_email(email: str) -> bool:
            return "@" in email and "." in email
        
        @staticmethod
        def is_valid_url(url: str) -> bool:
            return url.startswith(("http://", "https://"))
        
        @staticmethod
        def is_positive_number(num: float) -> bool:
            return isinstance(num, (int, float)) and num > 0
        
        @staticmethod
        def validate_required_fields(data: dict, required_fields: List[str]) -> List[str]:
            missing = []
            for field in required_fields:
                if field not in data or data[field] is None:
                    missing.append(field)
            return missing
    
    return ValidationHelper()


# Test markers configuration
def pytest_configure(config):
    """Configure custom test markers."""
    markers = [
        "slow: marks tests as slow (deselect with '-m \"not slow\"')",
        "unit: marks tests as unit tests", 
        "integration: marks tests as integration tests",
        "performance: marks tests as performance tests",
        "security: marks tests as security tests",
        "external: marks tests that require external services",
        "smoke: marks tests as smoke tests for CI/CD",
        "regression: marks tests as regression tests"
    ]
    
    for marker in markers:
        config.addinivalue_line("markers", marker)


# Test environment setup
def pytest_sessionstart(session):
    """Setup test environment."""
    # Set test environment variables
    os.environ["TESTING"] = "1"
    os.environ["LOG_LEVEL"] = "INFO"
    

def pytest_sessionfinish(session, exitstatus):
    """Cleanup after all tests."""
    # Clean up environment variables
    os.environ.pop("TESTING", None)
    os.environ.pop("LOG_LEVEL", None)


# Custom test collection
def pytest_collection_modifyitems(config, items):
    """Modify test collection to add markers based on test names."""
    for item in items:
        # Add slow marker to tests with 'slow' in name
        if "slow" in item.name.lower():
            item.add_marker(pytest.mark.slow)
        
        # Add integration marker to tests with 'integration' in name
        if "integration" in item.name.lower():
            item.add_marker(pytest.mark.integration)
            
        # Add unit marker to tests with 'unit' in name or in test_* files
        if "unit" in item.name.lower() or item.fspath.basename.startswith("test_"):
            item.add_marker(pytest.mark.unit)