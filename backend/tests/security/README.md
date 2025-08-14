# HODOS Marketing Platform Security Testing Suite

A comprehensive security testing framework designed specifically for the HODOS Marketing Platform, covering OWASP Top 10 vulnerabilities, authentication/authorization flaws, input validation issues, API security, and data protection compliance.

## 🚀 Quick Start

### Prerequisites

```bash
# Install dependencies
pip install -r requirements-dev.txt

# Additional security testing dependencies
pip install pytest-html pytest-xdist bandit safety
```

### Run All Security Tests

```bash
# Run comprehensive security scan
python tests/security/run_security_tests.py scan --target http://localhost:8000

# Run specific test categories
python tests/security/run_security_tests.py test-category auth
python tests/security/run_security_tests.py test-category input

# Run with pytest
python tests/security/run_security_tests.py pytest-run --verbose
```

## 📁 Test Structure

```
backend/tests/security/
├── README.md                           # This documentation
├── run_security_tests.py              # Main test runner and CLI
├── security_payloads.py               # Attack payloads and test vectors
├── security_helpers.py                # Security testing utilities
├── security_scanner.py                # Automated vulnerability scanner
├── security_report.py                 # Report generation and compliance assessment
├── test_authentication_security.py    # Authentication & session security tests
├── test_authorization_security.py     # Authorization & access control tests
├── test_input_validation_security.py  # Input validation & injection tests
├── test_api_security.py              # API security & configuration tests
└── test_data_security.py             # Data protection & privacy tests
```

## 🔍 Test Categories

### 1. Authentication Security (`test_authentication_security.py`)

**Tests for authentication bypass, token manipulation, and auth vulnerabilities:**

- **SQL Injection Authentication Bypass**: Tests SQL injection attempts on login endpoints
- **NoSQL Injection Bypass**: Tests NoSQL injection in authentication systems
- **JWT Security Vulnerabilities**: 
  - Algorithm confusion attacks (`none` algorithm)
  - Weak secret exploitation
  - Token expiration validation
  - Signature tampering detection
  - Malformed token handling
- **Session Security**:
  - Session fixation vulnerabilities
  - Concurrent session limits
  - Session regeneration on login
- **Password Security**:
  - Brute force protection
  - Password complexity requirements
  - Secure password hashing (bcrypt validation)
  - Timing attack resistance
- **Multi-Factor Authentication**:
  - MFA bypass attempts
  - TOTP code reuse prevention
  - Backup code security

**Key Test Methods:**
```python
async def test_sql_injection_login_bypass()
async def test_jwt_algorithm_confusion()
async def test_session_fixation()
async def test_password_brute_force_protection()
```

### 2. Authorization Security (`test_authorization_security.py`)

**Tests for permission escalation, access control, and role-based security:**

- **Role-Based Access Control (RBAC)**:
  - Admin vs regular user access validation
  - Read-only user write restrictions
  - Role escalation via API manipulation
  - Permission inheritance testing
- **Workspace Access Control**:
  - Cross-tenant data isolation
  - Workspace resource access validation
  - Workspace modification permissions
- **API Key Access Control**:
  - Scope restrictions enforcement
  - Rate limiting per API key
  - IP-based restrictions
- **Resource-Level Permissions**:
  - Campaign access permissions
  - Data sharing permissions
  - Fine-grained resource controls
- **Access Control Bypass Techniques**:
  - Parameter pollution bypass
  - HTTP method override bypass
  - Unicode normalization bypass
  - JSON parameter manipulation

**Key Test Methods:**
```python
async def test_privilege_escalation_attempts()
async def test_workspace_isolation()
async def test_api_key_scope_restrictions()
async def test_parameter_pollution_bypass()
```

### 3. Input Validation Security (`test_input_validation_security.py`)

**Tests for SQL injection, XSS, command injection, and input validation vulnerabilities:**

- **SQL Injection Testing**:
  - Union-based SQL injection
  - Blind/time-based SQL injection
  - Error-based SQL injection
  - Authentication bypass via SQL injection
- **Cross-Site Scripting (XSS)**:
  - Reflected XSS in parameters
  - Stored XSS in persistent data
  - DOM-based XSS sources
  - XSS filter bypass techniques
- **Command Injection**:
  - OS command injection
  - Template injection (Jinja2, etc.)
  - Code injection in dynamic contexts
- **Path Traversal**:
  - Directory traversal attacks
  - Zip slip vulnerabilities
  - File inclusion attacks
- **XML Vulnerabilities**:
  - XXE (XML External Entity) injection
  - XML bomb attacks
- **NoSQL Injection**:
  - MongoDB injection techniques
  - Document database exploits
- **Other Injection Types**:
  - Email header injection
  - HTTP header injection
  - LDAP injection

**Key Test Methods:**
```python
async def test_sql_injection_campaign_endpoints()
async def test_reflected_xss()
async def test_command_injection()
async def test_xxe_injection()
```

### 4. API Security (`test_api_security.py`)

**Tests for rate limiting, CORS, security headers, and API configuration:**

- **Rate Limiting**:
  - Authentication endpoint rate limiting
  - API endpoint rate limiting
  - Rate limit bypass attempts
  - Distributed rate limiting
  - Rate limit reset validation
- **CORS Configuration**:
  - CORS headers validation
  - Preflight request handling
  - Origin validation testing
  - Wildcard restrictions
  - CORS bypass attempts
- **Security Headers**:
  - Essential security headers presence
  - HSTS configuration
  - Content Security Policy (CSP)
  - Server information disclosure
  - Cache control for sensitive endpoints
- **HTTP Method Security**:
  - Unsupported HTTP methods
  - Method override security
  - OPTIONS method disclosure
- **API Versioning**:
  - Version enforcement
  - Deprecated version handling
- **Content Type Validation**:
  - Content type validation
  - Content type spoofing attacks

**Key Test Methods:**
```python
async def test_authentication_rate_limiting()
async def test_cors_origin_validation()
async def test_security_headers_present()
async def test_unsupported_http_methods()
```

### 5. Data Security (`test_data_security.py`)

**Tests for data leakage, PII exposure, encryption, and data handling:**

- **Data Leakage Prevention**:
  - Password exposure in responses
  - Sensitive data in error messages
  - Debug information exposure
  - Internal ID exposure
  - Cross-tenant data leakage
- **PII (Personally Identifiable Information) Protection**:
  - Email address exposure minimization
  - Phone number protection
  - SSN and credit card detection
  - PII in application logs
- **Data Encryption**:
  - Password encryption at rest (bcrypt validation)
  - Sensitive field encryption
  - Transmission encryption (HTTPS enforcement)
  - Data anonymization in analytics
- **Data Retention & Compliance**:
  - Soft delete implementation
  - GDPR data export functionality
  - Data purging capabilities
  - Data retention policies
- **Input Data Validation**:
  - Input sanitization testing
  - Data type validation
  - Special character handling
  - Input length validation

**Key Test Methods:**
```python
async def test_password_exposure_in_responses()
async def test_cross_tenant_data_leakage()
async def test_password_encryption_at_rest()
async def test_data_export_for_gdpr()
```

## 🛡️ Security Payloads (`security_payloads.py`)

Comprehensive collection of attack vectors and test payloads:

- **SQL Injection Payloads**: 18+ SQL injection vectors
- **XSS Payloads**: 18+ XSS attack vectors
- **Command Injection Payloads**: 21+ OS command injection vectors
- **Path Traversal Payloads**: 16+ directory traversal vectors
- **NoSQL Injection Payloads**: 15+ NoSQL-specific attacks
- **JWT Attack Payloads**: Token manipulation vectors
- **XXE Payloads**: XML external entity attacks
- **SSRF Payloads**: Server-side request forgery vectors
- **Template Injection Payloads**: Server-side template injection
- **File Upload Payloads**: Malicious file upload attempts
- **Email Injection Payloads**: Email header injection vectors
- **CORS Bypass Origins**: CORS policy bypass attempts

## 🧰 Security Helpers (`security_helpers.py`)

Utility classes and functions for security testing:

### `SecurityTestHelper`
- JWT token manipulation (none algorithm, tampering, expiration)
- Payload encoding (URL, base64, hex, unicode)
- CSRF token generation
- Malicious file creation
- Sensitive data pattern detection

### `AuthenticationBypassTester`
- SQL injection authentication bypass
- JWT vulnerability testing
- Session fixation testing

### `InputValidationTester`
- XSS vulnerability detection
- SQL injection testing
- Command injection testing  
- Path traversal testing

### `RateLimitTester`
- Rate limiting validation
- Bypass technique testing
- Distributed rate limiting

### `FileUploadTester`
- Malicious file upload testing
- File type restriction bypass

### `SecurityScanner`
- Comprehensive automated scanning
- OWASP Top 10 coverage
- Multi-endpoint testing

## 🤖 Automated Security Scanner (`security_scanner.py`)

Advanced automated vulnerability detection:

### Features
- **OWASP Top 10 2021 Coverage**: Complete coverage of all OWASP categories
- **Automated Endpoint Discovery**: Discovers API endpoints from OpenAPI spec
- **Business Logic Testing**: Tests for workflow and privilege escalation
- **Risk Assessment**: Calculates risk scores and impact analysis
- **Compliance Checking**: GDPR, PCI DSS, ISO 27001 assessments

### Usage
```python
from tests.security.security_scanner import AdvancedSecurityScanner, SecurityScanConfig

config = SecurityScanConfig(
    base_url="http://localhost:8000",
    test_user_credentials={"username": "test@example.com", "password": "test123"},
    max_payloads_per_test=20
)

scanner = AdvancedSecurityScanner(client, config)
results = await scanner.run_comprehensive_scan()
```

### Scan Categories
1. **Authentication Vulnerabilities**
2. **Authorization Flaws**  
3. **Input Validation Issues**
4. **API Security Problems**
5. **Data Security Concerns**
6. **OWASP Top 10 Specific Tests**
7. **Business Logic Flaws**
8. **Information Disclosure**

## 📊 Security Reporting (`security_report.py`)

Comprehensive security assessment reporting:

### Report Formats
- **Executive Summary**: Leadership-focused risk assessment
- **Technical Report**: Detailed findings with remediation steps
- **JSON Report**: Machine-readable results
- **SARIF Report**: Standard format for security tools
- **CSV Report**: Spreadsheet-compatible findings
- **Compliance Report**: Standards compliance assessment

### Compliance Standards
- **OWASP Top 10 2021**: Complete coverage assessment
- **GDPR**: Data protection compliance
- **PCI DSS**: Payment security standards
- **ISO 27001**: Information security management
- **NIST Cybersecurity Framework**: Risk management

### Usage
```python
from tests.security.security_report import SecurityReportGenerator

reporter = SecurityReportGenerator("./reports")
report_files = reporter.generate_comprehensive_report(scan_results)
```

## 🖥️ Command Line Interface

### Main Commands

```bash
# Run comprehensive security scan
python run_security_tests.py scan --target http://localhost:8000

# Run specific test category
python run_security_tests.py test-category auth --endpoint /api/v1/auth/token

# Generate reports from existing scan
python run_security_tests.py report --report-file scan_results.json

# Run with pytest
python run_security_tests.py pytest-run --verbose --markers "security"

# List available tests
python run_security_tests.py list-tests --format table

# Initialize configuration
python run_security_tests.py init
```

### Scan Options

```bash
--target URL              # Target API URL (default: http://localhost:8000)
--output-dir DIR          # Output directory (default: ./security_reports)
--severity LEVEL          # Minimum severity (CRITICAL/HIGH/MEDIUM/LOW/ALL)
--quick                   # Quick scan with fewer test cases
--include-owasp          # Include OWASP Top 10 tests
--max-requests NUM       # Maximum requests per test
--delay SECONDS          # Delay between requests
--config-file FILE       # Configuration file path
```

## ⚙️ Configuration

### Configuration File Format (`security_config.json`)

```json
{
  "target": {
    "base_url": "http://localhost:8000",
    "api_prefix": "/api/v1"
  },
  "authentication": {
    "test_user": {
      "username": "test@example.com",
      "password": "test_password"
    },
    "admin_user": {
      "username": "admin@example.com",
      "password": "admin_password"
    }
  },
  "scan_settings": {
    "max_payloads_per_test": 20,
    "request_delay": 0.1,
    "timeout": 30,
    "respect_rate_limits": true,
    "max_requests_per_second": 10
  },
  "test_categories": {
    "test_authentication": true,
    "test_authorization": true,
    "test_input_validation": true,
    "test_api_security": true,
    "test_data_security": true
  },
  "compliance": {
    "owasp_top_10": true,
    "pci_dss": false,
    "gdpr": true,
    "iso_27001": false
  },
  "reporting": {
    "severity_threshold": "MEDIUM",
    "include_remediation": true,
    "include_compliance": true,
    "formats": ["html", "json", "sarif"]
  }
}
```

## 🎯 OWASP Top 10 2021 Coverage

| OWASP Category | Coverage | Tests |
|---|---|---|
| **A01:2021 – Broken Access Control** | ✅ Complete | IDOR, Privilege escalation, Cross-tenant access |
| **A02:2021 – Cryptographic Failures** | ✅ Complete | Password hashing, Data encryption, TLS validation |
| **A03:2021 – Injection** | ✅ Complete | SQL, XSS, Command, XXE, Template injection |
| **A04:2021 – Insecure Design** | ✅ Partial | Business logic flaws, Workflow bypass |
| **A05:2021 – Security Misconfiguration** | ✅ Complete | Headers, CORS, Debug endpoints |
| **A06:2021 – Vulnerable Components** | ⚠️ Limited | Dependency scanning (external tools) |
| **A07:2021 – Authentication Failures** | ✅ Complete | JWT, Session, MFA, Brute force |
| **A08:2021 – Software/Data Integrity** | ✅ Partial | Input validation, Data tampering |
| **A09:2021 – Logging/Monitoring Failures** | ✅ Partial | PII in logs, Security event logging |
| **A10:2021 – Server-Side Request Forgery** | ✅ Complete | SSRF detection and prevention |

## 🔧 Integration with CI/CD

### GitHub Actions Example

```yaml
name: Security Tests
on: [push, pull_request]
jobs:
  security:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Setup Python
        uses: actions/setup-python@v2
        with:
          python-version: 3.11
      - name: Install dependencies
        run: |
          pip install -r requirements-dev.txt
      - name: Run security tests
        run: |
          python tests/security/run_security_tests.py scan --quick --severity HIGH
      - name: Upload security report
        uses: actions/upload-artifact@v2
        with:
          name: security-report
          path: security_reports/
```

### Pre-commit Hook

```yaml
# .pre-commit-config.yaml
repos:
  - repo: local
    hooks:
      - id: security-tests
        name: Security Tests
        entry: python tests/security/run_security_tests.py test-category all --severity HIGH
        language: system
        pass_filenames: false
```

## 📈 Performance Considerations

- **Rate Limiting**: Respects application rate limits to avoid overwhelming the system
- **Parallel Testing**: Some tests can be run in parallel using pytest-xdist
- **Quick Mode**: Reduced payload sets for faster CI/CD integration
- **Configurable Delays**: Adjustable request delays for different environments
- **Timeout Management**: Configurable timeouts for slow endpoints

## 🚨 Security Test Results Interpretation

### Severity Levels

- **CRITICAL**: Immediate security risk requiring emergency response
- **HIGH**: Significant security vulnerability requiring prompt attention  
- **MEDIUM**: Moderate security issue requiring planned remediation
- **LOW**: Minor security concern for future improvement
- **INFO**: Security information or best practice recommendations

### Risk Scoring

Risk scores are calculated on a 0-10 scale based on:
- Number and severity of vulnerabilities
- Confidence level of findings
- Potential business impact
- Exploitability assessment

### Exit Codes

- `0`: No critical or high-severity vulnerabilities found
- `1`: Critical or high-severity vulnerabilities detected

## 🛠️ Customization and Extension

### Adding New Test Cases

1. **Create test method** in appropriate test file:
```python
async def test_new_vulnerability(self, authenticated_client: AsyncClient):
    """Test for new vulnerability type."""
    response = await authenticated_client.post("/api/v1/endpoint", json={"test": "payload"})
    assert response.status_code != 200, "Vulnerability detected"
```

2. **Add payloads** to `security_payloads.py`:
```python
NEW_VULNERABILITY_PAYLOADS = [
    "payload1",
    "payload2",
    # ... more payloads
]
```

3. **Create helper methods** in `security_helpers.py`:
```python
async def test_new_vulnerability_type(self, endpoint: str) -> List[Dict[str, Any]]:
    """Helper method for testing new vulnerability."""
    # Implementation
```

### Custom Security Scanners

Extend the `AdvancedSecurityScanner` class:

```python
class CustomSecurityScanner(AdvancedSecurityScanner):
    async def _scan_custom_vulnerabilities(self, endpoints: List[str]):
        """Scan for custom vulnerabilities specific to your application."""
        # Implementation
```

## 📚 References

- [OWASP Top 10 2021](https://owasp.org/Top10/)
- [OWASP Testing Guide v4.0](https://owasp.org/www-project-web-security-testing-guide/)
- [NIST Cybersecurity Framework](https://www.nist.gov/cyberframework)
- [SARIF Specification](https://docs.oasis-open.org/sarif/sarif/v2.1.0/sarif-v2.1.0.html)
- [FastAPI Security](https://fastapi.tiangolo.com/tutorial/security/)
- [pytest Documentation](https://docs.pytest.org/)

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new security checks
4. Update documentation
5. Submit a pull request

## 📄 License

This security testing suite is part of the HODOS Marketing Platform and follows the same licensing terms.

---

**⚡ Quick Commands Cheat Sheet:**

```bash
# Quick security scan
python tests/security/run_security_tests.py scan --quick

# Test authentication only
python tests/security/run_security_tests.py test-category auth

# Generate configuration template
python tests/security/run_security_tests.py init

# List all available tests
python tests/security/run_security_tests.py list-tests

# Run with custom config
python tests/security/run_security_tests.py scan --config-file security_config.json
```

For support or questions about the security testing suite, please refer to the HODOS Marketing Platform documentation or contact the security team.