#!/bin/bash

# HODOS Marketing API Test Runner
# This script provides various options for running the test suite

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Default values
TEST_TYPE="all"
COVERAGE=false
PARALLEL=false
VERBOSE=false
REPORT=false
FAILFAST=false

# Help function
show_help() {
    echo "HODOS Marketing API Test Runner"
    echo ""
    echo "Usage: ./run_tests.sh [options]"
    echo ""
    echo "Options:"
    echo "  -t, --type TYPE      Test type to run (all, unit, integration, performance, security)"
    echo "  -c, --coverage       Run with coverage report"
    echo "  -p, --parallel       Run tests in parallel"
    echo "  -v, --verbose        Verbose output"
    echo "  -r, --report         Generate HTML test report"
    echo "  -f, --failfast       Stop on first failure"
    echo "  -h, --help           Show this help message"
    echo ""
    echo "Examples:"
    echo "  ./run_tests.sh                     # Run all tests"
    echo "  ./run_tests.sh -t unit -c          # Run unit tests with coverage"
    echo "  ./run_tests.sh -t integration -p    # Run integration tests in parallel"
    echo "  ./run_tests.sh -t security -v -f    # Run security tests verbosely, stop on failure"
}

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -t|--type)
            TEST_TYPE="$2"
            shift 2
            ;;
        -c|--coverage)
            COVERAGE=true
            shift
            ;;
        -p|--parallel)
            PARALLEL=true
            shift
            ;;
        -v|--verbose)
            VERBOSE=true
            shift
            ;;
        -r|--report)
            REPORT=true
            shift
            ;;
        -f|--failfast)
            FAILFAST=true
            shift
            ;;
        -h|--help)
            show_help
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            show_help
            exit 1
            ;;
    esac
done

# Build pytest command
PYTEST_CMD="pytest"

# Add test selection
case $TEST_TYPE in
    unit)
        echo -e "${BLUE}Running unit tests...${NC}"
        PYTEST_CMD="$PYTEST_CMD -m unit"
        ;;
    integration)
        echo -e "${BLUE}Running integration tests...${NC}"
        PYTEST_CMD="$PYTEST_CMD -m integration"
        ;;
    performance)
        echo -e "${BLUE}Running performance tests...${NC}"
        PYTEST_CMD="$PYTEST_CMD -m performance"
        ;;
    security)
        echo -e "${BLUE}Running security tests...${NC}"
        PYTEST_CMD="$PYTEST_CMD -m security"
        ;;
    all)
        echo -e "${BLUE}Running all tests...${NC}"
        ;;
    *)
        echo -e "${RED}Invalid test type: $TEST_TYPE${NC}"
        show_help
        exit 1
        ;;
esac

# Add coverage if requested
if [ "$COVERAGE" = true ]; then
    PYTEST_CMD="$PYTEST_CMD --cov=api --cov=services --cov=models --cov=core --cov-report=term-missing --cov-report=html"
fi

# Add parallel execution if requested
if [ "$PARALLEL" = true ]; then
    PYTEST_CMD="$PYTEST_CMD -n auto"
fi

# Add verbose output if requested
if [ "$VERBOSE" = true ]; then
    PYTEST_CMD="$PYTEST_CMD -vv"
fi

# Add HTML report if requested
if [ "$REPORT" = true ]; then
    PYTEST_CMD="$PYTEST_CMD --html=test_report.html --self-contained-html"
fi

# Add failfast if requested
if [ "$FAILFAST" = true ]; then
    PYTEST_CMD="$PYTEST_CMD -x"
fi

# Check if we're in the right directory
if [ ! -f "pytest.ini" ]; then
    echo -e "${RED}Error: pytest.ini not found. Are you in the backend directory?${NC}"
    exit 1
fi

# Check if virtual environment is activated
if [ -z "$VIRTUAL_ENV" ]; then
    echo -e "${YELLOW}Warning: Virtual environment not activated${NC}"
    echo "Activating virtual environment..."
    if [ -f "venv/bin/activate" ]; then
        source venv/bin/activate
    elif [ -f "../venv/bin/activate" ]; then
        source ../venv/bin/activate
    else
        echo -e "${RED}Error: Virtual environment not found${NC}"
        exit 1
    fi
fi

# Install test dependencies if needed
echo -e "${BLUE}Checking test dependencies...${NC}"
pip install -q pytest pytest-asyncio pytest-cov pytest-mock pytest-timeout pytest-xdist pytest-html faker

# Run database migrations for test database
echo -e "${BLUE}Setting up test database...${NC}"
export DATABASE_URL="sqlite+aiosqlite:///:memory:"
export TESTING=true

# Run the tests
echo -e "${BLUE}Running tests with command: $PYTEST_CMD${NC}"
echo ""

# Execute pytest and capture the exit code
set +e  # Don't exit immediately on test failure
$PYTEST_CMD
TEST_EXIT_CODE=$?
set -e

# Show results
echo ""
if [ $TEST_EXIT_CODE -eq 0 ]; then
    echo -e "${GREEN}✅ All tests passed!${NC}"
else
    echo -e "${RED}❌ Some tests failed!${NC}"
fi

# Show coverage report location if generated
if [ "$COVERAGE" = true ]; then
    echo ""
    echo -e "${BLUE}Coverage report generated:${NC}"
    echo "  - Terminal: See above"
    echo "  - HTML: htmlcov/index.html"
fi

# Show test report location if generated
if [ "$REPORT" = true ]; then
    echo ""
    echo -e "${BLUE}Test report generated: test_report.html${NC}"
fi

# Exit with the test exit code
exit $TEST_EXIT_CODE