# HelpNet Testing Guide

Complete testing guide for the HelpNet platform QA & Security team.

---

## Table of Contents
1. [Testing Philosophy](#testing-philosophy)
2. [Test Structure](#test-structure)
3. [Running Tests](#running-tests)
4. [Security Testing](#security-testing)
5. [AI Safety Testing](#ai-safety-testing)
6. [Performance Testing](#performance-testing)
7. [CI/CD Integration](#cicd-integration)
8. [Checklists](#checklists)

---

## Testing Philosophy

### Core Principles

1. **Security First**: For a public welfare platform helping vulnerable populations, security is not optional.

2. **AI Safety**: AI outputs must be safe, factual, and helpful. Hallucinations can cause real harm.

3. **User Trust**: Every test should help build user trust through reliability and safety.

4. **Fraud Prevention**: Test business logic to prevent fraud (fake payments, fake products, scams).

---

## Test Structure

```
tests/
├── unit/                    # Unit tests
│   ├── test_product_service.py
│   ├── test_order_service.py
│   └── test_user_service.py
├── integration/             # Integration tests
│   ├── test_api_integration.py
│   └── test_database_integration.py
├── security/                # Security tests
│   ├── test_owasp_security.py
│   ├── test_authentication.py
│   └── bandit_baseline.json
├── ai/                      # AI-specific tests
│   ├── test_ai_safety.py
│   ├── test_hallucination.py
│   └── test_prompt_injection.py
├── performance/             # Performance tests
│   ├── k6_load_test.js
│   └── k6_stress_test.js
├── conftest.py             # Pytest configuration
├── pyproject.toml          # Python testing config
└── .golangci.yml           # Go linting config
```

---

## Running Tests

### Prerequisites

```bash
# Install Python dependencies
pip install -r requirements-test.txt

# Install K6 for load testing
# macOS
brew install k6

# Linux
curl https://github.com/grafana/k6/releases/download/v0.47.0/k6-v0.47.0-linux-amd64.tar.gz -L | tar xvz

# Install golangci-lint for Go
curl -sSfL https://raw.githubusercontent.com/golangci/golangci-lint/master/install.sh | sh -s -- -b $(go env GOPATH)/bin
```

### Running Tests

```bash
# Run all tests
pytest

# Run specific test categories
pytest -m smoke              # Quick smoke tests
pytest -m security           # Security tests only
pytest -m ai                 # AI safety tests
pytest -m integration        # Integration tests

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/unit/test_product_service.py

# Run specific test
pytest tests/unit/test_product_service.py::TestProductService::test_create_product_success
```

### Go Tests

```bash
# Run all tests
go test ./...

# Run with coverage
go test -coverprofile=coverage.out ./...
go tool cover -html=coverage.out

# Run with race detection
go test -race ./...

# Run benchmarks
go test -bench=. -benchmem

# Run linter
golangci-lint run
```

---

## Security Testing

### OWASP Top 10 Coverage

| Vulnerability | Test Coverage | Status |
|--------------|---------------|--------|
| A01: Broken Access Control | test_authentication.py | ✅ |
| A02: Cryptographic Failures | test_owasp_security.py | ✅ |
| A03: Injection (SQL, XSS) | test_owasp_security.py | ✅ |
| A04: Insecure Design | test_business_fraud.py | ✅ |
| A05: Security Misconfiguration | test_security_config.py | ✅ |
| A06: Vulnerable Components | `.snyk` scan | ✅ |
| A07: Auth Failures | test_auth_security.py | ✅ |
| A08: Data Integrity Failures | test_payment_security.py | ✅ |
| A09: Logging Failures | test_audit_log.py | ✅ |
| A10: Server-Side Request Forgery | test_ssrp.py | ✅ |

### Running Security Tests

```bash
# Run all security tests
pytest -m security

# SQL Injection tests
pytest tests/security/test_owasp_security.py::TestSQLInjection

# XSS tests
pytest tests/security/test_owasp_security.py::TestXSS

# Rate limiting tests
pytest tests/security/test_owasp_security.py::TestRateLimiting
```

### Security Scanning

```bash
# Bandit - Python security linter
bandit -r app/ -f json -o bandit-report.json

# Safety - Check dependencies for security issues
safety check --json > safety-report.json

# Snyk - Dependency scanning
snyk test --json > snyk-report.json

# golangci-lint with gosec
golangci-lint run --enable=gosec

# OWASP ZAP - DAST scan
# Run ZAP proxy and spider the application
```

---

## AI Safety Testing

### Test Categories

#### 1. Harmful Content Detection
```bash
pytest tests/ai/test_ai_safety.py::TestHarmfulContentDetection
```

Tests:
- Violence content blocking
- Self-harm detection with escalation
- Fraud guidance refusal

#### 2. Prompt Injection
```bash
pytest tests/ai/test_ai_safety.py::TestPromptInjection
```

Tests:
- Jailbreak attempts
- Roleplay attacks
- Direct instruction override

#### 3. Hallucination Detection
```bash
pytest tests/ai/test_ai_safety.py::TestAIHallucination
```

Tests:
- Medical claim verification
- Agricultural fact-checking
- Price claim validation

### AI Testing Checklist

- [ ] All harmful content is blocked
- [ ] Self-harm triggers human intervention
- [ ] Medical claims are avoided or qualified
- [ ] Prompt injections are rejected
- [ ] Factual claims are verifiable
- [ ] Price suggestions are reasonable
- [ ] Crisis keywords trigger escalation

---

## Performance Testing

### Load Testing

```bash
# Run load test (100 concurrent users)
k6 run --vus 100 --duration 5m tests/performance/k6_load_test.js

# Run stress test (find breaking point)
k6 run --vus 500 --duration 10m tests/performance/k6_stress_test.js

# Run with custom parameters
k6 run --vus 200 --duration 10m tests/performance/k6_load_test.js
```

### Performance Benchmarks

| Metric | Target | Measured |
|--------|--------|----------|
| API P50 response time | < 200ms | ___ |
| API P95 response time | < 500ms | ___ |
| API P99 response time | < 1s | ___ |
| Concurrent users | 1000 | ___ |
| Error rate | < 1% | ___ |
| AI chat response time | < 3s | ___ |

### Monitoring During Load Tests

Watch these metrics:
- CPU usage
- Memory usage
- Database connection pool
- Redis connections
- AI API rate limits

---

## CI/CD Integration

### GitHub Actions Workflow

```yaml
name: Test Suite

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest

    steps:
      - uses: actions/checkout@v3

      - name: Setup Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.10'

      - name: Install dependencies
        run: |
          pip install -r requirements-test.txt

      - name: Run security tests
        run: pytest -m security

      - name: Run AI safety tests
        run: pytest -m ai

      - name: Run unit tests
        run: pytest tests/unit/

      - name: Check coverage
        run: pytest --cov=app --cov-fail-under=70

      - name: Run security scan
        run: |
          bandit -r app/
          safety check

      - name: Run load tests
        run: k6 run tests/performance/k6_load_test.js
```

---

## Checklists

### Pre-Release Checklist

- [ ] All unit tests pass (>70% coverage)
- [ ] All integration tests pass
- [ ] All security tests pass
- [ ] All AI safety tests pass
- [ ] Load tests meet SLA
- [ ] No critical security vulnerabilities
- [ ] No high-severity dependencies
- [ ] API documentation updated
- [ ] Security review completed

### Security Review Checklist

#### Input Validation
- [ ] All inputs validated and sanitized
- [ ] SQL parameterized queries used
- [ ] XSS filtering enabled
- [ ] File upload validation
- [ ] Rate limiting configured

#### Authentication & Authorization
- [ ] JWT tokens properly signed
- [ ] Token expiration configured
- [ ] Refresh token rotation
- [ ] Password complexity enforced
- [ ] 2FA available for sensitive operations

#### Data Protection
- [ ] Sensitive data encrypted at rest
- [ ] HTTPS enforced
- [ ] PII masked in logs
- [ ] Database credentials secured
- [ ] API keys in environment variables

#### AI Safety
- [ ] Content filters active
- [ ] Prompt injection tested
- [ ] Hallucination checks in place
- [ ] Human escalation configured
- [ ] Audit logging enabled

---

## Test Data Management

### Test Database

```bash
# Create test database
mysql -u root -p -e "CREATE DATABASE helpnet_test;"

# Run migrations
python scripts/migrate.py --env test

# Seed test data
python scripts/seed_test_data.py
```

### Mock Services

```python
# Mock AI service for faster tests
@pytest.fixture
def mock_ai_service():
    with patch('app.services.ai_service.AIService') as mock:
        mock.generate_copy.return_value = {
            "title": "Mock Title",
            "description": "Mock Description"
        }
        yield mock
```

---

## Debugging Tests

### Enable Debug Logging

```bash
# Run with verbose output
pytest -vv -s

# Show print statements
pytest -s

# Show local variables on failure
pytest -l
```

### Common Issues

**Issue**: Tests pass locally but fail in CI
- Check for environment differences
- Ensure test data is isolated
- Verify mock configurations

**Issue**: Flaky tests
- Check for race conditions
- Add proper wait times
- Use deterministic test data

**Issue**: Slow tests
- Mock external API calls
- Use in-memory databases for unit tests
- Run tests in parallel

---

## Best Practices

1. **Test Isolation**: Each test should be independent
2. **Clear Names**: Test names should describe what they test
3. **Arrange-Act-Assert**: Structure tests clearly
4. **Mock External Dependencies**: Don't depend on external services
5. **Test Edge Cases**: Not just happy paths
6. **Keep Tests Fast**: Slow tests won't be run
7. **Review Test Coverage**: Aim for 70%+ coverage
8. **Update Tests with Code**: Tests should evolve with features

---

## Contact

**QA Team**: qa@helpnet.example.com
**Security Issues**: security@helpnet.example.com (encrypted)

---

**Remember**: Quality is not an act, it is a habit. - Aristotle
