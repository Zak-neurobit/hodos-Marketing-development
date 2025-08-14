# HODOS Marketing Platform - Security Configuration Guide

## Overview

This guide covers the security configuration for the HODOS Marketing Platform. Follow these steps to ensure your deployment is secure.

## Quick Start

### 1. Generate Secure Secrets

```bash
# Generate all required secrets
python backend/scripts/generate_secrets.py

# Validate your .env file
python backend/scripts/generate_secrets.py --validate
```

### 2. Environment Setup

1. Copy `.env.example` to `.env`:
   ```bash
   cp backend/.env.example backend/.env
   ```

2. Replace all placeholder values with the generated secrets
3. Never commit `.env` to version control

## Security Checklist

### Critical (Must Do)

- [ ] Generate new `SECRET_KEY` using the secret generator
- [ ] Set strong database password (min 20 characters)
- [ ] Configure HTTPS in production
- [ ] Enable all security headers
- [ ] Set `DEBUG=False` in production
- [ ] Use PostgreSQL instead of SQLite in production
- [ ] Configure proper CORS origins
- [ ] Enable rate limiting
- [ ] Set up error monitoring (Sentry)

### API Keys & Integration Security

- [ ] Store all API keys in environment variables
- [ ] Use webhook secrets for all integrations
- [ ] Rotate API keys every 90 days
- [ ] Implement API key scoping where possible
- [ ] Monitor API key usage

### Password Policy

The platform enforces the following password requirements:

- Minimum 12 characters
- At least one uppercase letter
- At least one lowercase letter
- At least one digit
- At least one special character
- No common patterns or dictionary words

### Environment-Specific Configuration

#### Development
```env
ENVIRONMENT=development
DEBUG=True
DATABASE_URL=sqlite+aiosqlite:///./hodos_dev.db
SESSION_COOKIE_SECURE=False
```

#### Production
```env
ENVIRONMENT=production
DEBUG=False
DATABASE_URL=postgresql+asyncpg://user:password@host:port/dbname
SESSION_COOKIE_SECURE=True
HSTS_ENABLED=True
```

## Secret Management Best Practices

### 1. Secret Generation

Always use cryptographically secure methods:

```python
from backend.core.security import SecretGenerator

# Generate different types of secrets
secret_key = SecretGenerator.generate_secret_key()
api_key = SecretGenerator.generate_api_key()
webhook_secret = SecretGenerator.generate_webhook_secret()
password = SecretGenerator.generate_password()
```

### 2. Secret Storage

#### Development
- Use `.env` files
- Never commit to version control
- Use different secrets than production

#### Production
- Use environment variables
- Consider secret management services:
  - AWS Secrets Manager
  - HashiCorp Vault
  - Azure Key Vault
  - Google Secret Manager

### 3. Secret Rotation

Implement regular rotation:
- API Keys: Every 90 days
- Passwords: Every 90 days
- Webhook Secrets: Every 180 days
- JWT Secret: Every 365 days

## Security Headers

The platform automatically sets these headers when `SECURITY_HEADERS_ENABLED=True`:

- `Strict-Transport-Security` (HSTS)
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `X-XSS-Protection: 1; mode=block`
- `Content-Security-Policy`
- `Referrer-Policy: strict-origin-when-cross-origin`

## Database Security

### Connection Security
- Use SSL/TLS for database connections
- Implement connection pooling with proper limits
- Use read-only replicas where possible

### Query Security
- All queries use parameterized statements
- Input validation on all user data
- Principle of least privilege for DB users

## API Security

### Authentication
- JWT tokens with short expiration
- Refresh token rotation
- Multi-factor authentication support

### Rate Limiting
Configure per-tier limits:
```env
RATE_LIMIT_FREE_TIER=100
RATE_LIMIT_STARTER_TIER=1000
RATE_LIMIT_PROFESSIONAL_TIER=10000
RATE_LIMIT_ENTERPRISE_TIER=100000
```

### Input Validation
- Type checking with Pydantic
- Length limits on all string inputs
- File upload restrictions
- SQL injection prevention

## Monitoring & Logging

### Security Events to Monitor
- Failed login attempts
- API key usage anomalies
- Rate limit violations
- Suspicious patterns
- Error rates

### Logging Configuration
```env
LOG_LEVEL=INFO
LOG_FORMAT=json
SENTRY_DSN=your-sentry-dsn
```

## Incident Response

### If a Secret is Compromised

1. **Immediate Actions**
   - Revoke the compromised secret
   - Generate a new secret
   - Update all systems using the secret
   - Check logs for unauthorized access

2. **Investigation**
   - Review access logs
   - Identify exposure window
   - Assess potential impact
   - Document findings

3. **Prevention**
   - Implement additional monitoring
   - Review security practices
   - Update incident response plan

## Compliance Considerations

### GDPR
- Data encryption at rest and in transit
- Right to deletion implementation
- Data portability features
- Privacy by design

### SOC 2
- Access controls
- Audit logging
- Change management
- Incident response

### PCI DSS (if processing payments)
- Tokenization with Stripe
- No credit card storage
- Secure transmission
- Regular security scans

## Security Tools

### Built-in Utilities

```python
# Validate password strength
from backend.core.security import SecurityValidator

is_valid, errors = SecurityValidator.validate_password_strength(password)

# Check if secret is production-ready
is_ready = SecurityValidator.is_production_ready_secret(secret)

# Verify webhook signatures
from backend.core.security import WebhookSecurity

is_valid = WebhookSecurity.verify_signature(payload, signature, secret)
```

### External Tools

- **OWASP ZAP**: Security scanning
- **Bandit**: Python security linting
- **Safety**: Dependency vulnerability scanning
- **SQLMap**: SQL injection testing

## Common Security Mistakes to Avoid

1. **Hardcoded Secrets**
   - Never put secrets in code
   - Use environment variables

2. **Weak Passwords**
   - Enforce strong password policy
   - Use the password generator

3. **Missing HTTPS**
   - Always use HTTPS in production
   - Enable HSTS

4. **Exposed Debug Info**
   - Set `DEBUG=False` in production
   - Custom error pages

5. **Unvalidated Input**
   - Validate all user input
   - Use Pydantic models

## Getting Help

- Security issues: security@hodos.ai
- Documentation: https://docs.hodos.ai/security
- Support: support@hodos.ai

**Remember**: Security is not a one-time setup but an ongoing process. Regular reviews and updates are essential.