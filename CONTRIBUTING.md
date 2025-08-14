# HODOS Marketing Platform - Development Guidelines

**Last Updated: January 2025**

## Important Notice

HODOS Marketing Platform is **proprietary commercial software**. This is NOT an open source project. 

These guidelines are for:
- Internal HODOS development team members
- Authorized contractors with signed agreements
- Partner developers with licensing agreements

## Access Requirements

Before accessing the codebase, you must have:
1. Signed Non-Disclosure Agreement (NDA)
2. Signed development/contractor agreement
3. Been granted repository access by HODOS management

## Development Process

### 1. Getting Access
- Contact: dev-access@hodos.marketing
- Provide your GitHub username
- Sign required agreements
- Await access approval

### 2. Development Environment
```bash
# After being granted access
git clone https://github.com/hodos-private/marketing-platform.git
cd marketing-platform

# Use provided credentials for private registries
npm config set @hodos:registry https://npm.hodos.marketing
npm config set //npm.hodos.marketing/:_authToken YOUR_TOKEN
```

### 3. Code Standards

#### Security First
- Never commit API keys or secrets
- Use environment variables
- Follow OWASP guidelines
- Report security issues immediately to security@hodos.marketing

#### Python Guidelines
- Follow PEP 8
- Type hints required
- 100% test coverage for new features
- Docstrings for all public methods

#### TypeScript Guidelines
- Strict mode enabled
- No `any` types
- React functional components only
- Comprehensive prop types

### 4. Intellectual Property

**All code written for HODOS Marketing Platform becomes property of HODOS Marketing.**

- Do not copy code to personal projects
- Do not share code snippets publicly
- All algorithms and methods are proprietary
- Violations will result in legal action

### 5. Commit Guidelines

```bash
# Format: type(scope): message
feat(agents): add LinkedIn specialist agent
fix(billing): correct subscription calculation
docs(api): update endpoint documentation
perf(db): optimize campaign queries
```

### 6. Code Review Process

1. All code must be reviewed by senior developers
2. Security review required for:
   - Authentication changes
   - Payment processing
   - Data access modifications
   - External API integrations

3. Performance review required for:
   - Database schema changes
   - API endpoint modifications
   - AI agent implementations

### 7. Testing Requirements

- Unit tests: Required for all functions
- Integration tests: Required for API endpoints
- E2E tests: Required for critical user flows
- Performance tests: Required for data-heavy operations

```bash
# Minimum test coverage
- Overall: 85%
- Critical paths: 95%
- New features: 100%
```

### 8. Documentation

Required documentation:
- API endpoints (OpenAPI/Swagger)
- Database schema changes
- AI agent configurations
- Integration guides
- Performance benchmarks

### 9. Deployment Process

1. Feature branches deploy to dev environment
2. Main branch deploys to staging
3. Tagged releases deploy to production
4. All deployments require approval

### 10. Communication Channels

- **Slack**: #hodos-dev (internal only)
- **Issues**: GitHub Issues (private repo)
- **Security**: security@hodos.marketing
- **Questions**: dev-team@hodos.marketing

## Confidentiality Agreement

By accessing this codebase, you agree to:

1. Maintain strict confidentiality of all code, algorithms, and business logic
2. Not discuss implementation details outside of authorized channels
3. Not use learned techniques in competing products
4. Return or destroy all code copies upon termination of agreement
5. Report any unauthorized access or security concerns immediately

## Legal Consequences

Unauthorized sharing, copying, or distribution of this code will result in:
- Immediate termination of access
- Legal action for breach of contract
- Pursuit of damages
- Criminal prosecution where applicable

## Contact Information

- **Development Lead**: dev-lead@hodos.marketing
- **Security Team**: security@hodos.marketing
- **Legal Department**: legal@hodos.marketing
- **HR/Contracts**: contracts@hodos.marketing

---

**© 2024-2025 HODOS Marketing. All Rights Reserved. Proprietary and Confidential.**