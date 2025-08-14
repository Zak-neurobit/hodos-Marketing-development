# HODOS Marketing API Test Suite

## Overview

This comprehensive test suite provides extensive coverage for the HODOS Marketing Platform API, including unit tests, integration tests, performance tests, and security tests.

## Test Structure

```
backend/tests/
├── base.py                         # Base test classes and utilities
├── conftest.py                     # Pytest fixtures and configuration
├── factories.py                    # Test data factories
├── test_utils.py                   # Advanced testing utilities
├── test_validation_helpers.py      # Validation and security test helpers
├── test_integration_scenarios.py   # Complex integration test scenarios
├── test_error_handling.py          # Comprehensive error handling tests
├── test_rate_limiting.py           # Rate limiting tests
│
├── test_campaigns_api.py           # Campaign management tests
├── test_analytics_api.py           # Analytics endpoint tests
├── test_ai_content_api.py          # AI content generation tests
├── test_platforms_api.py           # Platform integration tests
├── test_billing_api.py             # Billing and subscription tests
│
├── test_auth.py                    # Authentication tests
├── test_security_headers.py        # Security header tests
├── test_api_performance.py         # Performance benchmarks
└── test_api_security.py            # Security-focused tests
```

## Key Features

### 1. Base Test Infrastructure

#### APITestBase Class (`base.py`)
- Common assertion methods for API responses
- Helper methods for creating test resources
- Standardized error checking
- Rate limiting test utilities

#### Test Data Factories (`factories.py`)
- Comprehensive factories for all data models
- Realistic test data generation
- Edge case data generation
- Configurable data creation

### 2. Advanced Test Utilities

#### Validation Test Helper (`test_validation_helpers.py`)
- **Edge Case Generation**: Automatically generates edge cases for different field types
- **Schema Validation**: Validates response schemas against expected structures
- **Field Constraint Testing**: Tests min/max values, patterns, enums
- **Security Testing**: XSS, SQL injection, and other security payloads

#### Performance Testing (`test_utils.py`)
- **Load Testing**: Concurrent request testing with metrics
- **Performance Timing**: Measure operation durations
- **Time Series Data**: Generate realistic time-based test data

### 3. Comprehensive Test Scenarios

#### Integration Tests (`test_integration_scenarios.py`)
- **Complete User Journey**: From signup to campaign launch
- **Cross-Functional Scenarios**: Multi-platform campaigns, AI optimization
- **Error Recovery**: Platform failures, payment issues
- **Performance Scenarios**: High-volume operations, complex queries

#### Error Handling (`test_error_handling.py`)
- **Authentication Errors**: Invalid tokens, expired sessions
- **Validation Errors**: Missing fields, invalid data types
- **Business Logic Errors**: Rule violations, constraint failures
- **External Service Failures**: API timeouts, service unavailability

#### Rate Limiting (`test_rate_limiting.py`)
- **Enforcement Testing**: Verify limits are applied correctly
- **Different Keys**: User-based, IP-based, workspace-based
- **Burst Protection**: Concurrent request handling
- **Distributed Systems**: Redis-based coordination

## Running Tests

### All Tests
```bash
pytest backend/tests/
```

### Specific Test Categories
```bash
# Unit tests only
pytest backend/tests/ -m unit

# Integration tests
pytest backend/tests/ -m integration

# Performance tests
pytest backend/tests/ -m performance

# Security tests
pytest backend/tests/ -m security

# Exclude slow tests
pytest backend/tests/ -m "not slow"
```

### Individual Test Files
```bash
# Campaign tests
pytest backend/tests/test_campaigns_api.py

# Error handling tests
pytest backend/tests/test_error_handling.py -v
```

### With Coverage
```bash
pytest backend/tests/ --cov=backend --cov-report=html
```

## Test Fixtures

### Authentication
- `auth_headers`: Headers with valid auth token
- `admin_headers`: Admin user authentication
- `authenticated_clients`: Multiple users with different roles

### Database
- `db_session`: Async database session
- `test_user`: Basic test user
- `test_workspace`: Test workspace
- `test_campaign`: Test campaign with data

### Mocking
- `mock_platform_service`: Mocked platform integrations
- `mock_ai_service`: Mocked AI service
- `mock_stripe`: Mocked payment processor
- `mock_redis`: Mocked Redis for caching/rate limiting

## Writing New Tests

### 1. Use the Base Class
```python
from tests.base import APITestBase

class TestNewFeature(APITestBase):
    async def test_feature(self, auth_headers):
        response = await self.client.post(
            "/api/new-feature/",
            json={"data": "value"},
            headers=auth_headers
        )
        data = self.assert_response_ok(response, 201)
        assert data["field"] == "expected_value"
```

### 2. Use Factories for Test Data
```python
from tests.factories import CampaignFactory

campaign_data = CampaignFactory.create_campaign_data(
    workspace_id=str(workspace.id),
    platforms=["facebook", "google"]
)
```

### 3. Test Edge Cases
```python
from tests.test_validation_helpers import ValidationTestHelper

edge_cases = ValidationTestHelper.generate_edge_cases("email", "user_email")
for case in edge_cases:
    response = await self.client.post(
        "/api/endpoint/",
        json={"email": case["value"]},
        headers=auth_headers
    )
    # Assert appropriate response
```

### 4. Test Security
```python
from tests.test_validation_helpers import SecurityTestHelper

malicious_inputs = SecurityTestHelper.generate_malicious_inputs("xss")
for payload in malicious_inputs:
    response = await self.client.post(
        "/api/endpoint/",
        json={"field": payload["payload"]},
        headers=auth_headers
    )
    assert response.status_code in [400, 422]  # Should reject
```

## Performance Benchmarks

### Expected Response Times
- Simple CRUD operations: < 200ms
- Complex queries: < 500ms
- AI content generation: < 2s
- Bulk operations: < 5s

### Load Testing Targets
- 100 concurrent users
- 1000 requests/minute per endpoint
- 95% success rate under load
- p95 response time < 1s

## Security Testing

### Coverage Areas
1. **Input Validation**: XSS, SQL injection, command injection
2. **Authentication**: Token validation, session management
3. **Authorization**: Resource access control, privilege escalation
4. **Rate Limiting**: Burst protection, distributed limiting
5. **Data Protection**: Sensitive data masking, encryption

### Security Headers Checked
- X-Content-Type-Options
- X-Frame-Options
- X-XSS-Protection
- Strict-Transport-Security
- Content-Security-Policy
- Referrer-Policy

## Continuous Integration

### GitHub Actions Workflow
```yaml
name: API Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Run tests
        run: |
          docker-compose -f docker-compose.test.yml up -d
          pytest backend/tests/ --cov=backend
```

## Best Practices

1. **Isolation**: Each test should be independent
2. **Cleanup**: Use fixtures that auto-cleanup
3. **Mocking**: Mock external services appropriately
4. **Assertions**: Use descriptive assertions
5. **Performance**: Mark slow tests appropriately
6. **Documentation**: Document complex test scenarios

## Troubleshooting

### Common Issues

1. **Database Connection Errors**
   - Ensure test database is running
   - Check TEST_DATABASE_URL in conftest.py

2. **Rate Limit Tests Failing**
   - May need to adjust timing for CI environment
   - Check Redis connection for distributed tests

3. **External Service Mocks**
   - Ensure mocks match actual service interfaces
   - Update mocks when services change

### Debug Mode
```bash
# Run with verbose output
pytest backend/tests/ -v -s

# Run specific test with debugging
pytest backend/tests/test_campaigns_api.py::TestCampaignsAPI::test_create_campaign -vv
```

## Maintenance

### Regular Tasks
1. Update factories when models change
2. Add tests for new endpoints
3. Review and update security payloads
4. Monitor test execution times
5. Update mocks for external services

### Test Coverage Goals
- Overall coverage: > 90%
- Critical paths: 100%
- Error handling: 100%
- Security features: 100%