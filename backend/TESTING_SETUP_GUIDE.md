# HODOS Marketing Backend Testing Framework Setup

## 📋 Overview

This document describes the complete testing framework setup for the HODOS Marketing backend, including pytest configuration, test structure, and usage examples.

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Virtual environment activated
- Dependencies installed

### Run Tests
```bash
# Basic test run
pytest tests/test_simple_example.py --no-cov -v

# Using the automated test runner
./test_runner.sh

# Using Python test runner
python run_tests_simple.py
```

## 📦 Installed Testing Packages

### Core Testing Framework
- **pytest==8.4.1** - Main testing framework
- **pytest-asyncio==1.1.0** - Async test support
- **pytest-cov==6.2.1** - Code coverage reporting
- **pytest-mock==3.14.1** - Enhanced mocking
- **pytest-xdist==3.8.0** - Parallel test execution

### HTTP & API Testing
- **httpx==0.28.1** - HTTP client for testing
- **pytest-httpx==0.35.0** - HTTP testing utilities

### Database Testing
- **pytest-postgresql==7.0.2** - PostgreSQL testing support
- **factory-boy==3.3.3** - Test data factories

### Mocking & Fixtures
- **faker==37.5.3** - Generate fake data
- **freezegun==1.5.5** - Time mocking
- **responses==0.25.8** - HTTP response mocking

### Code Quality
- **black==25.1.0** - Code formatting
- **flake8==7.3.0** - Code linting
- **mypy==1.17.1** - Type checking
- **isort==6.0.1** - Import sorting

### Performance & Load Testing
- **pytest-benchmark==5.1.0** - Performance benchmarks
- **locust==2.34.0** - Load testing framework

### Security Testing
- **bandit==1.8.6** - Security vulnerability scanner
- **safety==3.6.0** - Dependency security checker

### Enhanced Output
- **pytest-sugar==1.1.1** - Better test output
- **pytest-clarity==1.0.1** - Better assertion diffs
- **pytest-watch==4.2.0** - Auto-run tests on changes

## ⚙️ Configuration Files

### pytest.ini
Located at: `/backend/pytest.ini`

Key configurations:
- **Test discovery**: Automatically finds `test_*.py` files in `tests/` directory
- **Markers**: Predefined markers for categorizing tests (unit, integration, slow, etc.)
- **Coverage**: Configured for backend modules with HTML/XML reports
- **Async support**: Auto-detection of async tests
- **Output formatting**: Structured logging and reporting

### pyproject.toml
Located at: `/backend/pyproject.toml`

Contains:
- **Ruff configuration**: Code linting and formatting
- **MyPy settings**: Type checking configuration
- **Coverage settings**: Alternative coverage configuration

### conftest.py
Located at: `/backend/tests/conftest.py`

Provides:
- **Fixtures**: Reusable test components (database, users, campaigns, etc.)
- **Mocks**: Pre-configured mocks for external services
- **Test utilities**: Helper functions for testing
- **Environment setup**: Test-specific configurations

## 🏗️ Test Structure

```
backend/
├── tests/
│   ├── conftest.py                 # Test fixtures and configuration
│   ├── test_simple_example.py      # Example tests demonstrating features
│   ├── e2e/                        # End-to-end tests
│   ├── performance/                # Performance and load tests
│   └── security/                   # Security-focused tests
├── pytest.ini                     # Main pytest configuration
├── pyproject.toml                  # Additional tool configurations
├── test_runner.sh                  # Comprehensive test runner script
└── run_tests_simple.py             # Python-based test runner
```

## 🎯 Test Markers

Use markers to categorize and selectively run tests:

### Available Markers
- `@pytest.mark.unit` - Fast, isolated unit tests
- `@pytest.mark.integration` - Tests requiring external services
- `@pytest.mark.performance` - Performance and benchmark tests
- `@pytest.mark.security` - Security-focused tests
- `@pytest.mark.slow` - Tests taking more than 5 seconds
- `@pytest.mark.external` - Tests requiring external APIs
- `@pytest.mark.smoke` - Quick smoke tests for CI/CD
- `@pytest.mark.regression` - Regression tests for bug fixes

### Usage Examples
```python
@pytest.mark.unit
def test_user_creation():
    """Fast unit test for user creation."""
    pass

@pytest.mark.integration
@pytest.mark.slow
async def test_database_integration():
    """Integration test with database."""
    pass
```

## 🔧 Running Tests

### Basic Commands
```bash
# Run all tests
pytest

# Run specific file
pytest tests/test_simple_example.py

# Run with verbose output
pytest -v

# Run without coverage
pytest --no-cov
```

### Selective Testing
```bash
# Run only unit tests
pytest -m unit

# Run only integration tests
pytest -m integration

# Skip slow tests
pytest -m "not slow"

# Run tests matching pattern
pytest -k "Calculator"

# Run tests in specific file matching pattern
pytest tests/test_simple_example.py -k "async"
```

### Parallel Execution
```bash
# Run tests in parallel
pytest -n auto

# Run with specific number of workers
pytest -n 4
```

### Coverage Reporting
```bash
# Generate HTML coverage report
pytest --cov=backend --cov-report=html

# Generate XML coverage report
pytest --cov=backend --cov-report=xml

# Show missing lines in terminal
pytest --cov=backend --cov-report=term-missing
```

### Debugging Options
```bash
# Stop on first failure
pytest -x

# Show local variables on failure
pytest --tb=long

# Run last failed tests only
pytest --lf

# Run failed tests first, then the rest
pytest --ff
```

## 🏃‍♂️ Test Runners

### 1. Shell Script Runner
```bash
./test_runner.sh
```
- Comprehensive test suite with all options
- Interactive coverage report generation
- Colored output and progress indicators
- Shows available commands and markers

### 2. Python Script Runner
```bash
python run_tests_simple.py
```
- Programmatic test execution
- Multiple test configurations
- Success/failure tracking
- Detailed output capture

## 📊 Coverage Reports

### HTML Report
After running tests with coverage:
```bash
pytest --cov=backend --cov-report=html
open htmlcov/index.html  # View in browser
```

### Terminal Report
```bash
pytest --cov=backend --cov-report=term-missing
```

### Coverage Configuration
- **Minimum coverage**: Currently set to 20% (adjustable)
- **Source tracking**: Monitors all backend modules
- **Branch coverage**: Enabled for comprehensive analysis
- **Exclusions**: Tests, migrations, and cache directories excluded

## 🔍 Example Test File

The `tests/test_simple_example.py` file demonstrates:
- Basic function testing
- Class-based tests
- Parameterized tests
- Async function testing
- Fixture usage
- Exception testing
- Mocking examples
- Different test markers

## 📝 Writing New Tests

### Basic Test Structure
```python
import pytest
from typing import Any

def test_basic_function():
    """Test basic functionality."""
    result = my_function(input_data)
    assert result == expected_output

@pytest.mark.asyncio
async def test_async_function():
    """Test async functionality."""
    result = await async_function()
    assert result is not None

class TestMyClass:
    """Group related tests in a class."""
    
    def test_method_one(self):
        assert True
    
    def test_method_two(self):
        assert True
```

### Using Fixtures
```python
def test_with_database(db_session):
    """Test using database fixture."""
    user = create_user(db_session, email="test@example.com")
    assert user.email == "test@example.com"

def test_with_mock_service(mock_api_client):
    """Test using mock fixture."""
    response = mock_api_client.get("/api/test")
    assert response.status_code == 200
```

## 🛠️ Development Workflow

### 1. Test-Driven Development
```bash
# Watch files and auto-run tests
pytest-watch

# Run specific tests during development
pytest tests/test_my_feature.py -v --no-cov
```

### 2. Pre-commit Testing
```bash
# Run fast tests before commit
pytest -m "unit and not slow" --no-cov

# Run full test suite
pytest
```

### 3. CI/CD Testing
```bash
# Generate JUnit XML for CI
pytest --junitxml=test-results.xml

# Run with coverage for CI
pytest --cov=backend --cov-report=xml --cov-report=term
```

## 🔧 Troubleshooting

### Common Issues

1. **Import Errors**
   ```bash
   # Add current directory to Python path
   export PYTHONPATH="${PYTHONPATH}:$(pwd)"
   
   # Or run with -s flag
   pytest -s
   ```

2. **Async Test Issues**
   ```bash
   # Ensure pytest-asyncio is installed
   pip install pytest-asyncio
   
   # Check asyncio mode in pytest.ini
   asyncio_mode = auto
   ```

3. **Coverage Issues**
   ```bash
   # Run without coverage for faster testing
   pytest --no-cov
   
   # Adjust coverage threshold in pytest.ini
   --cov-fail-under=20
   ```

### Performance Issues
```bash
# Run tests in parallel
pytest -n auto

# Skip slow tests during development
pytest -m "not slow"

# Use minimal output
pytest -q
```

## 📚 Additional Resources

### Documentation
- [pytest documentation](https://docs.pytest.org/)
- [pytest-asyncio documentation](https://pytest-asyncio.readthedocs.io/)
- [Coverage.py documentation](https://coverage.readthedocs.io/)

### Best Practices
- Keep tests fast and isolated
- Use descriptive test names
- Test edge cases and error conditions
- Mock external dependencies
- Use fixtures for common setup
- Group related tests in classes
- Use markers for test categorization

## ✅ Verification Steps

To verify your testing setup is working:

1. **Basic functionality**: `pytest tests/test_simple_example.py --no-cov -v`
2. **Marker filtering**: `pytest -m unit --no-cov`
3. **Coverage reporting**: `pytest --cov=tests --cov-report=term`
4. **Parallel execution**: `pytest -n 2 --no-cov`
5. **Test runner scripts**: `./test_runner.sh` or `python run_tests_simple.py`

## 🎉 Ready to Test!

Your HODOS Marketing backend testing framework is now fully configured and ready for use. Start writing tests, use the provided examples as templates, and leverage the comprehensive tooling for effective test-driven development.

---

**Happy Testing! 🧪🚀**