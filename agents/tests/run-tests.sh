#!/bin/bash
# HelpNet Test Runner Script
# Run all tests with proper setup and teardown

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

# Environment
export PYTHONPATH="${PROJECT_ROOT}:${PYTHONPATH}"
export TEST_DATABASE_URL="${TEST_DATABASE_URL:-mysql+aiomysql://root:123456@localhost:3306/helpnet_test}"
export TEST_API_BASE_URL="${TEST_API_BASE_URL:-http://localhost:8000}"

# Functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_dependencies() {
    log_info "Checking dependencies..."

    # Check Python
    if ! command -v python &> /dev/null; then
        log_error "Python not found. Please install Python 3.10+"
        exit 1
    fi

    # Check pytest
    if ! python -m pytest --version &> /dev/null; then
        log_warn "pytest not found. Installing..."
        pip install pytest pytest-asyncio pytest-cov pytest-timeout
    fi

    # Check K6
    if ! command -v k6 &> /dev/null; then
        log_warn "k6 not found. Performance tests will be skipped."
    fi

    log_info "Dependencies OK"
}

setup_test_db() {
    log_info "Setting up test database..."

    # Check if MySQL is running
    if ! mysqladmin ping -h localhost -u root -p123456 --silent 2>/dev/null; then
        log_error "MySQL not running. Please start MySQL first."
        exit 1
    fi

    # Create test database
    mysql -u root -p123456 -e "DROP DATABASE IF EXISTS helpnet_test; CREATE DATABASE helpnet_test;"

    # Run migrations
    if [ -f "scripts/migrate.py" ]; then
        python scripts/migrate.py --env test
    fi

    log_info "Test database ready"
}

run_unit_tests() {
    log_info "Running unit tests..."

    python -m pytest tests/unit/ \
        -v \
        --tb=short \
        --cov=app \
        --cov-report=term-missing \
        --cov-report=html:htmlcov/unit \
        --junitxml=reports/unit-tests.xml
}

run_integration_tests() {
    log_info "Running integration tests..."

    python -m pytest tests/integration/ \
        -v \
        --tb=short \
        -m integration \
        --junitxml=reports/integration-tests.xml
}

run_security_tests() {
    log_info "Running security tests..."

    # Python security tests
    python -m pytest tests/security/ \
        -v \
        --tb=short \
        -m security \
        --junitxml=reports/security-tests.xml

    # Bandit security scan
    if command -v bandit &> /dev/null; then
        log_info "Running Bandit security scan..."
        bandit -r app/ -f json -o reports/bandit-report.json || true
    fi

    # Safety dependency scan
    if command -v safety &> /dev/null; then
        log_info "Running Safety dependency scan..."
        safety check --json --output reports/safety-report.json || true
    fi
}

run_ai_tests() {
    log_info "Running AI safety tests..."

    python -m pytest tests/ai/ \
        -v \
        --tb=short \
        -m ai \
        --junitxml=reports/ai-tests.xml
}

run_performance_tests() {
    log_info "Running performance tests..."

    if ! command -v k6 &> /dev/null; then
        log_warn "k6 not found. Skipping performance tests."
        return
    fi

    # Create reports directory
    mkdir -p reports/performance

    # Run load test
    k6 run \
        --out json=reports/performance/load-test.json \
        tests/performance/k6_load_test.js || true
}

run_all_tests() {
    log_info "Running complete test suite..."

    # Create reports directory
    mkdir -p reports

    # Run test categories
    run_unit_tests
    run_integration_tests
    run_security_tests
    run_ai_tests

    log_info "Test suite completed!"
    log_info "Coverage report: htmlcov/index.html"
}

generate_report() {
    log_info "Generating test report..."

    # Combine all test results
    if [ -d "reports" ]; then
        echo "Test Report - $(date)" > reports/test-summary.txt
        echo "========================" >> reports/test-summary.txt

        # Count tests
        if [ -f "reports/unit-tests.xml" ]; then
            echo "Unit tests: $(grep -c "testcase" reports/unit-tests.xml)" >> reports/test-summary.txt
        fi
        if [ -f "reports/security-tests.xml" ]; then
            echo "Security tests: $(grep -c "testcase" reports/security-tests.xml)" >> reports/test-summary.txt
        fi
        if [ -f "reports/ai-tests.xml" ]; then
            echo "AI tests: $(grep -c "testcase" reports/ai-tests.xml)" >> reports/test-summary.txt
        fi

        cat reports/test-summary.txt
    fi
}

# Main
case "${1:-all}" in
    unit)
        run_unit_tests
        ;;
    integration)
        run_integration_tests
        ;;
    security)
        run_security_tests
        ;;
    ai)
        run_ai_tests
        ;;
    performance)
        run_performance_tests
        ;;
    all)
        check_dependencies
        setup_test_db
        run_all_tests
        generate_report
        ;;
    ci)
        # CI mode - minimal setup, fail fast
        export CI=true
        check_dependencies
        run_unit_tests
        run_security_tests
        run_ai_tests
        ;;
    *)
        echo "Usage: $0 {unit|integration|security|ai|performance|all|ci}"
        exit 1
        ;;
esac
