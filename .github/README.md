# CI/CD Pipeline Documentation

This directory contains the comprehensive CI/CD pipeline for the HODOS Marketing
platform, implementing industry best practices for automated testing, security
scanning, building, and deployment.

## 📁 Pipeline Overview

### Core Workflows

#### 🔄 [`main.yml`](./workflows/main.yml) - Primary CI/CD Pipeline

**Triggers:** Push to `main`/`develop`, Pull Requests, Manual dispatch

**Pipeline Stages:**

1. **Code Quality & Security Checks**
   - Python linting (flake8, black, isort)
   - TypeScript/JavaScript linting (ESLint)
   - Type checking (mypy, TypeScript)
   - Security scanning (Bandit, Safety)
   - Format validation (Prettier)

2. **Backend Tests**
   - Unit tests with pytest
   - Integration tests with PostgreSQL/Redis
   - Code coverage reporting (70% minimum)
   - Test result artifacts

3. **Frontend Tests**
   - Unit tests with Vitest
   - End-to-end tests with Playwright
   - Coverage reporting
   - Visual regression testing

4. **Docker Image Building**
   - Multi-platform builds (AMD64, ARM64)
   - Layer caching optimization
   - Image vulnerability scanning
   - Container registry publishing

5. **Performance Testing**
   - Load testing with Locust
   - Performance regression detection
   - Resource utilization monitoring

6. **Deployment Readiness Gate**
   - Aggregates all pipeline results
   - Blocks deployment on failures
   - Success/failure notifications

#### 🔒 [`security.yml`](./workflows/security.yml) - Security Scanning Pipeline

**Triggers:** Daily at 2 AM UTC, Push to `main`/`develop`, Manual dispatch

**Security Layers:**

1. **Dependency Scanning**
   - Python dependencies (Safety, Bandit)
   - JavaScript/TypeScript dependencies (npm audit)
   - Automated SARIF reporting

2. **Static Application Security Testing (SAST)**
   - CodeQL analysis for Python and JavaScript
   - Semgrep security pattern detection
   - Custom security rule enforcement

3. **Container Security**
   - Trivy vulnerability scanning
   - Dockle best practices validation
   - Base image security verification

4. **Secret Detection**
   - GitLeaks secret scanning
   - TruffleHog verified secret detection
   - Historical commit analysis

5. **Infrastructure as Code Security**
   - Dockerfile security scanning
   - Kubernetes manifest validation
   - Docker Compose security checks

#### 🚀 [`deploy.yml`](./workflows/deploy.yml) - Deployment Pipeline

**Triggers:** Successful CI/CD completion, Manual dispatch with environment selection

**Deployment Features:**

1. **Intelligent Deployment Routing**
   - `develop` branch → Staging environment
   - `main` branch → Production environment
   - Manual environment selection available

2. **Pre-deployment Safety**
   - Automatic backup creation
   - Current state preservation
   - Rollback image tagging

3. **Progressive Deployment**
   - Health checks at each stage
   - Smoke test validation
   - Real-time monitoring

4. **Rollback Capabilities**
   - Automatic failure recovery
   - Manual rollback triggers
   - Version-specific rollback

5. **Post-deployment Monitoring**
   - 10-minute continuous monitoring
   - Performance baseline validation
   - Error rate threshold checking

### 🤖 Dependency Management

#### [`dependabot.yml`](./dependabot.yml) - Automated Dependency Updates

**Schedule:** Daily for critical dependencies, Weekly for others

**Managed Dependencies:**

- **Python Backend**: FastAPI, SQLAlchemy, LangChain, Security libraries
- **Node.js Frontend**: Next.js, React, TypeScript, Testing frameworks
- **Docker Images**: Base images, security updates
- **GitHub Actions**: Workflow action updates
- **Infrastructure**: Kubernetes, Terraform, Helm charts
- **Mobile**: React Native, Expo dependencies

**Features:**

- Intelligent dependency grouping
- Security-first update prioritization
- Automated testing before merge
- Custom commit message formatting
- Reviewer assignment automation

## 🔧 Setup Requirements

### Repository Secrets

#### Production Deployment

```bash
PRODUCTION_KUBE_CONFIG      # Base64 encoded kubectl config
PRODUCTION_API_TOKEN        # API token for health checks
```

#### Staging Deployment

```bash
STAGING_KUBE_CONFIG         # Base64 encoded kubectl config
STAGING_API_TOKEN           # API token for health checks
```

#### Container Registry

```bash
GITHUB_TOKEN               # Automatic (GitHub provides)
```

#### Optional Notifications

```bash
SLACK_WEBHOOK              # Slack notification webhook
DISCORD_WEBHOOK            # Discord notification webhook
GITLEAKS_LICENSE          # GitLeaks enterprise license
```

### Repository Variables

#### Environment Configuration

```bash
PYTHON_VERSION=3.11
NODE_VERSION=18
REGISTRY=ghcr.io
```

### Branch Protection Rules

Configure these branch protection rules in GitHub:

#### `main` branch

- Require status checks before merging
- Require up-to-date branches before merging
- Required checks: `code-quality`, `backend-tests`, `frontend-tests`, `security-scan`
- Require review from code owners
- Dismiss stale reviews when new commits are pushed
- Restrict pushes to administrators and service accounts

#### `develop` branch

- Require status checks before merging
- Required checks: `code-quality`, `backend-tests`, `frontend-tests`
- Require at least 1 review
- Allow force pushes by administrators

## 📊 Pipeline Status & Metrics

### Success Criteria

- **Code Quality**: All linting and formatting checks pass
- **Tests**: Minimum 70% code coverage, all tests pass
- **Security**: No high/critical vulnerabilities, clean secret scan
- **Performance**: No significant regression from baseline
- **Deployment**: Health checks pass, smoke tests successful

### Monitoring Dashboard

- Pipeline success/failure rates
- Test coverage trends
- Security vulnerability trends
- Deployment frequency and success rates
- Mean time to recovery (MTTR)

## 🚨 Troubleshooting

### Common Issues

#### Pipeline Failures

1. **Test Failures**
   - Check test logs in Actions tab
   - Verify database/service connections
   - Review test environment configuration

2. **Security Scan Failures**
   - Review SARIF reports in Security tab
   - Update vulnerable dependencies
   - Address secret detection alerts

3. **Build Failures**
   - Check Docker build logs
   - Verify base image availability
   - Review dependency installation

4. **Deployment Failures**
   - Check Kubernetes cluster connectivity
   - Verify secrets and ConfigMaps
   - Review resource quotas and limits

#### Manual Interventions

1. **Emergency Rollback**

   ```bash
   # Trigger manual rollback
   gh workflow run deploy.yml \
     -f environment=production \
     -f rollback_version=<previous-sha>
   ```

2. **Skip Security Scans** (Emergency only)

   ```bash
   # Add to commit message to skip scans
   git commit -m "fix: critical hotfix [skip-security]"
   ```

3. **Manual Deployment**

   ```bash
   # Deploy specific version
   gh workflow run deploy.yml \
     -f environment=staging \
     -f rollback_version=<target-sha>
   ```

### Performance Optimization

#### Pipeline Speed

- Parallel job execution
- Docker layer caching
- Dependency caching
- Test parallelization

#### Resource Usage

- Efficient runner selection
- Job timeout configuration
- Artifact retention policies
- Cache cleanup automation

## 🎯 Best Practices

### Development Workflow

1. Create feature branch from `develop`
2. Implement changes with tests
3. Run local quality checks
4. Submit PR to `develop`
5. Address pipeline feedback
6. Merge to `develop` after approval
7. Deploy to staging automatically
8. Test in staging environment
9. Create PR from `develop` to `main`
10. Deploy to production after merge

### Security Guidelines

- Never commit secrets or API keys
- Use environment variables for configuration
- Regularly update dependencies
- Monitor security scan results
- Address vulnerabilities promptly

### Testing Strategy

- Write tests before implementation
- Maintain high code coverage
- Include integration tests
- Test deployment processes
- Monitor production performance

## 📈 Continuous Improvement

### Metrics Collection

- Pipeline execution times
- Test reliability scores
- Security vulnerability trends
- Deployment success rates
- Developer productivity metrics

### Regular Reviews

- Monthly pipeline performance review
- Quarterly security assessment
- Dependency update strategy evaluation
- Developer experience feedback

### Automation Enhancements

- Auto-merge for minor dependency updates
- Intelligent test selection
- Predictive failure detection
- Performance regression alerts

## 🤝 Contributing

### Pipeline Changes

1. Test changes in feature branch
2. Validate YAML syntax
3. Document configuration changes
4. Update this README
5. Submit PR for review

### Adding New Checks

1. Add to appropriate workflow file
2. Update required checks in branch protection
3. Document expected behavior
4. Include troubleshooting guide

---

## 📞 Support

For pipeline issues or questions:

- Create issue in this repository
- Check GitHub Actions documentation
- Review pipeline logs and artifacts
- Contact DevOps team for infrastructure issues

**Last Updated:** January 2025
**Pipeline Version:** 1.0.0
