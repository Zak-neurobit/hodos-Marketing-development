# HODOS Marketing Platform - Test Suite Documentation

## Overview

This directory contains the comprehensive test suite for the HODOS Marketing Platform. Our testing strategy ensures reliability, performance, and security across all components.

## Test Structure

```
tests/
├── README.md                    # This file
├── conftest.py                  # Shared fixtures and configuration
├── test_config.py              # Test configuration and utilities
├── test_auth.py                # Basic authentication tests
├── test_auth_enhanced.py       # Enhanced auth (2FA, OAuth, etc.)
├── test_youtube_ads.py         # YouTube Ads integration tests
├── test_ghl_integration.py     # GoHighLevel CRM tests
├── test_crewai_agents.py       # CrewAI agent tests
├── test_campaigns.py           # Campaign management tests
├── test_analytics.py           # Analytics and reporting tests
├── test_billing.py             # Stripe billing tests
├── test_websocket.py           # WebSocket real-time tests
├── integration/                # Integration test suite
├── e2e/                        # End-to-end test scenarios
└── performance/                # Performance and load tests
```

## Running Tests

### Quick Start

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html

# Run specific test file
pytest tests/test_youtube_ads.py

# Run tests by marker
pytest -m unit          # Fast unit tests
pytest -m integration   # Integration tests
pytest -m crewai       # CrewAI agent tests
```

### Using the Test Runner

```bash
# Run full CI pipeline
python run_tests.py ci

# Run only unit tests
python run_tests.py unit

# Run tests in parallel (4 workers)
python run_tests.py parallel 4

# Run specific test
python run_tests.py specific tests/test_youtube_ads.py::TestYouTubeAdsAPI::test_create_youtube_campaign
```

## Test Categories

### 1. Unit Tests (`@pytest.mark.unit`)
- Fast, isolated tests
- No external dependencies
- Mock all external services
- Run in < 0.1s per test

Example:
```python
@pytest.mark.unit
async def test_password_hashing():
    password = "SecurePass123!"
    hashed = get_password_hash(password)
    assert verify_password(password, hashed)
```

### 2. Integration Tests (`@pytest.mark.integration`)
- Test component interactions
- May use test database
- Mock external APIs
- Run in < 1s per test

Example:
```python
@pytest.mark.integration
async def test_campaign_creation_flow(authenticated_client, db_session):
    response = await authenticated_client.post("/api/v1/campaigns", json=campaign_data)
    assert response.status_code == 201
```

### 3. E2E Tests (`@pytest.mark.e2e`)
- Complete user workflows
- Real database and services
- Minimal mocking
- Run in < 10s per test

### 4. CrewAI Tests (`@pytest.mark.crewai`)
- Test AI agent behaviors
- Agent collaboration
- Memory and tool usage
- Task execution

## Key Test Fixtures

### Authentication
- `test_user`: Creates a test user
- `auth_headers`: Provides JWT auth headers
- `authenticated_client`: HTTP client with auth

### Database
- `db_session`: Async database session
- `test_workspace`: Creates test workspace
- `test_campaign`: Creates test campaign

### Mocking
- `mock_openai_response`: Mock AI responses
- `mock_google_ads_response`: Mock Google Ads API
- `mock_stripe_response`: Mock payment processing

## Testing Best Practices

### 1. Test Naming
```python
# Good
async def test_create_youtube_campaign_with_valid_data_returns_201():
    pass

# Bad
async def test_campaign():
    pass
```

### 2. Arrange-Act-Assert
```python
async def test_example():
    # Arrange
    test_data = create_test_data()
    
    # Act
    result = await perform_action(test_data)
    
    # Assert
    assert result.status == "success"
```

### 3. Use Fixtures
```python
# Good
async def test_with_fixture(authenticated_client, test_campaign):
    response = await authenticated_client.get(f"/campaigns/{test_campaign.id}")
    
# Bad
async def test_without_fixture():
    client = create_client()
    login = await client.post("/login", ...)
    campaign = await client.post("/campaigns", ...)
```

### 4. Mock External Services
```python
@patch('services.youtube_ads_service.GoogleAdsClient')
async def test_youtube_integration(mock_client):
    mock_client.return_value.create_campaign.return_value = {"id": "123"}
    # Test logic here
```

## Coverage Requirements

- Overall: 80% minimum
- Core services: 90% minimum
- API endpoints: 85% minimum
- Utility functions: 95% minimum

Check coverage:
```bash
pytest --cov=. --cov-report=term-missing
```

## Performance Testing

Run performance benchmarks:
```bash
pytest tests/performance/ --benchmark-only
```

Load testing with Locust:
```bash
locust -f tests/performance/locustfile.py --host=http://localhost:8000
```

## Security Testing

Run security scans:
```bash
# Bandit for code security
bandit -r . -x ./venv,./tests

# Safety for dependency vulnerabilities
safety check
```

## Continuous Integration

Tests run automatically on:
- Every push to main/develop
- Every pull request
- Nightly full test suite

See `.github/workflows/tests.yml` for CI configuration.

## Writing New Tests

### 1. Create Test File
```python
# tests/test_new_feature.py
import pytest
from tests.test_config import *

class TestNewFeature:
    @pytest.mark.asyncio
    async def test_feature_behavior(self, authenticated_client):
        # Test implementation
        pass
```

### 2. Add Fixtures if Needed
```python
# In conftest.py or test file
@pytest_asyncio.fixture
async def new_fixture(db_session):
    # Setup
    yield fixture_data
    # Teardown
```

### 3. Use Appropriate Markers
```python
@pytest.mark.unit  # For unit tests
@pytest.mark.integration  # For integration tests
@pytest.mark.slow  # For slow tests
@pytest.mark.crewai  # For AI agent tests
```

## Debugging Tests

### Run with Debugging Output
```bash
pytest -s -vv tests/test_file.py::test_name
```

### Use Python Debugger
```python
import pdb; pdb.set_trace()  # Add breakpoint
```

### Check Test Database
```bash
# Connect to test database
psql postgresql://postgres:postgres@localhost/hodos_marketing_test
```

## Common Issues

### 1. Async Test Issues
```python
# Wrong
def test_async_function():
    result = async_function()  # Won't work

# Correct
@pytest.mark.asyncio
async def test_async_function():
    result = await async_function()
```

### 2. Database State
```python
# Ensure clean state
async def test_with_clean_db(db_session):
    # Each test gets fresh db session
    # Automatic rollback after test
```

### 3. Mock Reset
```python
# Reset mocks between tests
@pytest.fixture(autouse=True)
def reset_mocks():
    yield
    mock_object.reset_mock()
```

## Test Data Management

### Using Factories
```python
# tests/factories.py
import factory

class UserFactory(factory.Factory):
    class Meta:
        model = User
    
    email = factory.Faker('email')
    username = factory.Faker('user_name')
    full_name = factory.Faker('name')
```

### Test Data Builders
```python
# tests/builders.py
class CampaignBuilder:
    def __init__(self):
        self.data = default_campaign_data()
    
    def with_budget(self, budget):
        self.data['budget'] = budget
        return self
    
    def build(self):
        return self.data
```

## Contributing

1. Write tests for new features
2. Ensure tests pass locally
3. Check coverage meets requirements
4. Update test documentation
5. Submit PR with passing CI

## Resources

- [Pytest Documentation](https://docs.pytest.org/)
- [Pytest-asyncio](https://github.com/pytest-dev/pytest-asyncio)
- [Testing Best Practices](https://testdriven.io/blog/testing-python/)
- [HODOS Testing Standards](./TESTING_STANDARDS.md)