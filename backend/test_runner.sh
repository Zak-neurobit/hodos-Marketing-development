#!/bin/bash

# HODOS Marketing Backend Test Runner
# This script demonstrates various pytest commands and configurations

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_header() {
    echo -e "\n${BLUE}================================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}================================================${NC}\n"
}

print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️ $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

# Check if we're in the right directory
if [[ ! -f "pytest.ini" ]]; then
    print_error "pytest.ini not found. Please run from backend directory."
    exit 1
fi

# Activate virtual environment
if [[ -f "venv/bin/activate" ]]; then
    source venv/bin/activate
    print_success "Virtual environment activated"
else
    print_warning "Virtual environment not found, using system Python"
fi

print_header "HODOS Marketing Backend Test Suite"

echo "Current directory: $(pwd)"
echo "Python version: $(python --version 2>&1)"
echo "Pytest version: $(pytest --version 2>&1)"

print_header "1. Basic Test Discovery"
echo "Collecting all tests without running them:"
pytest --collect-only tests/test_simple_example.py

print_header "2. Run Simple Tests (No Coverage)"
echo "Running basic tests without coverage reporting:"
pytest tests/test_simple_example.py -v --no-cov --tb=short

print_header "3. Run Tests by Markers"
echo "Running only unit tests:"
pytest tests/test_simple_example.py -m "unit" --no-cov -v

echo -e "\nRunning only slow tests:"
pytest tests/test_simple_example.py -m "slow" --no-cov -v

echo -e "\nRunning integration tests:"
pytest tests/test_simple_example.py -m "integration" --no-cov -v

print_header "4. Run Tests by Pattern"
echo "Running tests with 'Calculator' in the name:"
pytest tests/test_simple_example.py -k "Calculator" --no-cov -v

echo -e "\nRunning async tests:"
pytest tests/test_simple_example.py -k "async" --no-cov -v

print_header "5. Parallel Test Execution"
echo "Running tests in parallel (if pytest-xdist is available):"
if python -c "import pytest_xdist" 2>/dev/null; then
    pytest tests/test_simple_example.py -n auto --no-cov
    print_success "Parallel execution completed"
else
    print_warning "pytest-xdist not available, skipping parallel tests"
fi

print_header "6. Test Output Options"
echo "Running with minimal output:"
pytest tests/test_simple_example.py --no-cov -q

echo -e "\nRunning with detailed failure info:"
pytest tests/test_simple_example.py --no-cov --tb=long -x

print_header "7. Generate Test Report"
echo "Generating JUnit XML report:"
pytest tests/test_simple_example.py --no-cov --junitxml=test-results.xml

if [[ -f "test-results.xml" ]]; then
    print_success "Test report generated: test-results.xml"
    echo "First few lines of the report:"
    head -n 10 test-results.xml
else
    print_warning "Test report not generated"
fi

print_header "8. Coverage Report (Optional)"
read -p "Generate coverage report? This may take longer (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "Generating coverage report:"
    pytest tests/test_simple_example.py --cov=tests --cov-report=html:htmlcov --cov-report=term
    
    if [[ -d "htmlcov" ]]; then
        print_success "HTML coverage report generated in htmlcov/ directory"
        echo "Open htmlcov/index.html in your browser to view the report"
    fi
else
    print_success "Skipping coverage report"
fi

print_header "9. Test Performance"
echo "Running performance benchmark (if available):"
if python -c "import pytest_benchmark" 2>/dev/null; then
    pytest tests/test_simple_example.py -k "not slow" --no-cov --benchmark-skip
    print_success "Benchmark tests completed"
else
    print_warning "pytest-benchmark not available, skipping performance tests"
fi

print_header "10. Test Summary"
echo "Running final test suite with summary:"
pytest tests/test_simple_example.py --no-cov --tb=short -v --color=yes

print_header "✅ Test Runner Completed Successfully!"

echo -e "\n${GREEN}🎉 All test configurations completed!${NC}"
echo -e "\n${BLUE}Useful pytest commands for development:${NC}"
echo "  pytest tests/                          # Run all tests"
echo "  pytest tests/test_file.py              # Run specific file"  
echo "  pytest -m unit                         # Run only unit tests"
echo "  pytest -m \"not slow\"                  # Skip slow tests"
echo "  pytest -k \"test_name\"                 # Run tests matching pattern"
echo "  pytest -x                              # Stop on first failure"
echo "  pytest -v                              # Verbose output"
echo "  pytest --lf                            # Run last failed tests"
echo "  pytest --ff                            # Run failures first"
echo "  pytest --no-cov                        # Skip coverage"
echo "  pytest --cov-report=html               # Generate HTML coverage"
echo "  pytest -n auto                         # Run in parallel"

echo -e "\n${BLUE}Test markers available:${NC}"
echo "  @pytest.mark.unit                      # Unit tests"
echo "  @pytest.mark.integration               # Integration tests"
echo "  @pytest.mark.slow                      # Slow tests"
echo "  @pytest.mark.performance               # Performance tests"
echo "  @pytest.mark.security                  # Security tests"
echo "  @pytest.mark.external                  # Tests requiring external services"

print_success "Ready for testing! 🚀"