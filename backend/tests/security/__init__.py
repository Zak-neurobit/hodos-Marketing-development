"""
HODOS Marketing Platform Security Testing Suite

A comprehensive security testing framework covering:
- Authentication and authorization vulnerabilities
- Input validation and injection attacks  
- API security misconfigurations
- Data protection and privacy compliance
- OWASP Top 10 2021 coverage
- Automated vulnerability scanning
- Compliance reporting (GDPR, PCI DSS, ISO 27001)

Key Components:
- security_payloads.py: Attack vectors and test payloads
- security_helpers.py: Security testing utilities and helpers  
- security_scanner.py: Automated vulnerability scanner
- security_report.py: Comprehensive security reporting
- test_*_security.py: Categorized security test suites
- run_security_tests.py: CLI interface and test orchestration

Usage:
    python tests/security/run_security_tests.py scan --target http://localhost:8000
    python tests/security/run_security_tests.py test-category auth
    pytest tests/security/ -v
"""

__version__ = "1.0.0"
__author__ = "HODOS Marketing Security Team"

# Import key classes for easy access
from .security_helpers import (
    SecurityTestHelper,
    AuthenticationBypassTester,
    InputValidationTester,
    RateLimitTester,
    FileUploadTester,
    SecurityScanner,
)

from .security_scanner import (
    AdvancedSecurityScanner,
    SecurityScanConfig,
    SecurityFinding,
)

from .security_report import (
    SecurityReportGenerator,
    ComplianceStatus,
    RiskAssessment,
)

__all__ = [
    # Security helpers
    "SecurityTestHelper",
    "AuthenticationBypassTester", 
    "InputValidationTester",
    "RateLimitTester",
    "FileUploadTester",
    "SecurityScanner",
    
    # Advanced scanner
    "AdvancedSecurityScanner",
    "SecurityScanConfig", 
    "SecurityFinding",
    
    # Reporting
    "SecurityReportGenerator",
    "ComplianceStatus",
    "RiskAssessment",
]

# Metadata
SECURITY_CATEGORIES = [
    "Authentication Security",
    "Authorization Security", 
    "Input Validation Security",
    "API Security",
    "Data Security",
]

OWASP_TOP_10_2021 = [
    "A01:2021 – Broken Access Control",
    "A02:2021 – Cryptographic Failures", 
    "A03:2021 – Injection",
    "A04:2021 – Insecure Design",
    "A05:2021 – Security Misconfiguration",
    "A06:2021 – Vulnerable and Outdated Components",
    "A07:2021 – Identification and Authentication Failures",
    "A08:2021 – Software and Data Integrity Failures", 
    "A09:2021 – Security Logging and Monitoring Failures",
    "A10:2021 – Server-Side Request Forgery (SSRF)",
]

COMPLIANCE_STANDARDS = [
    "OWASP Top 10 2021",
    "GDPR (General Data Protection Regulation)",
    "PCI DSS (Payment Card Industry Data Security Standard)", 
    "ISO 27001 (Information Security Management)",
    "NIST Cybersecurity Framework",
]