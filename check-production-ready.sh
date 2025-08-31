#!/bin/bash

# HODOS Marketing - Production Readiness Checker
# Validates that all systems are ready for production deployment

set -e

echo "🔍 HODOS Marketing Platform - Production Readiness Check"
echo "========================================================"
echo ""

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m'

# Counters
TOTAL_CHECKS=0
PASSED_CHECKS=0
WARNINGS=0
FAILURES=0

# Functions
check_pass() {
    echo -e "${GREEN}✅${NC} $1"
    ((TOTAL_CHECKS++))
    ((PASSED_CHECKS++))
}

check_warn() {
    echo -e "${YELLOW}⚠️${NC}  $1"
    ((TOTAL_CHECKS++))
    ((WARNINGS++))
}

check_fail() {
    echo -e "${RED}❌${NC} $1"
    ((TOTAL_CHECKS++))
    ((FAILURES++))
}

section() {
    echo ""
    echo -e "${BLUE}━━━ $1 ━━━${NC}"
}

# ============================================================================
# 1. FILE SYSTEM CHECKS
# ============================================================================
section "File System Checks"

# Check required files
FILES=(
    ".env.production.example"
    "docker-compose.production.yml"
    "deploy-production.sh"
    "backend/requirements.txt"
    "frontend/package.json"
    "nginx/nginx.production.conf"
)

for file in "${FILES[@]}"; do
    if [ -f "$file" ]; then
        check_pass "Required file exists: $file"
    else
        check_fail "Missing required file: $file"
    fi
done

# Check agent files (should be 42 individual files)
AGENT_COUNT=$(ls backend/agents/*.py 2>/dev/null | grep -v __pycache__ | grep -v __init__ | wc -l)
if [ "$AGENT_COUNT" -ge 42 ]; then
    check_pass "All $AGENT_COUNT agent files present"
else
    check_fail "Only $AGENT_COUNT agent files found (expected 42+)"
fi

# ============================================================================
# 2. DOCKER & DEPENDENCIES
# ============================================================================
section "Docker & Dependencies"

# Check Docker
if command -v docker &> /dev/null; then
    DOCKER_VERSION=$(docker --version | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -1)
    check_pass "Docker installed: v$DOCKER_VERSION"
else
    check_fail "Docker not installed"
fi

# Check Docker Compose
if command -v docker-compose &> /dev/null; then
    COMPOSE_VERSION=$(docker-compose --version | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -1)
    check_pass "Docker Compose installed: v$COMPOSE_VERSION"
else
    check_fail "Docker Compose not installed"
fi

# Check if Docker daemon is running
if docker info &> /dev/null; then
    check_pass "Docker daemon is running"
else
    check_fail "Docker daemon is not running"
fi

# ============================================================================
# 3. ENVIRONMENT CONFIGURATION
# ============================================================================
section "Environment Configuration"

if [ -f ".env.production" ]; then
    check_pass "Production environment file exists"
    
    # Check for required environment variables
    REQUIRED_VARS=(
        "DATABASE_URL"
        "REDIS_URL"
        "JWT_SECRET"
        "OPENAI_API_KEY"
        "DOMAIN_NAME"
    )
    
    for var in "${REQUIRED_VARS[@]}"; do
        if grep -q "^$var=" .env.production; then
            if grep -q "^$var=.*CHANGE_ME" .env.production; then
                check_warn "$var needs to be configured"
            else
                check_pass "$var is configured"
            fi
        else
            check_fail "$var is missing"
        fi
    done
else
    check_warn "No .env.production file found (will use .env.production.example)"
fi

# ============================================================================
# 4. PYTHON DEPENDENCIES
# ============================================================================
section "Python Dependencies"

# Check Python version
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version | grep -oE '[0-9]+\.[0-9]+')
    if (( $(echo "$PYTHON_VERSION >= 3.11" | bc -l) )); then
        check_pass "Python version: $PYTHON_VERSION"
    else
        check_warn "Python $PYTHON_VERSION found (3.11+ recommended)"
    fi
else
    check_fail "Python 3 not installed"
fi

# Check critical Python packages
PYTHON_PACKAGES=(
    "fastapi"
    "langraph"
    "openai"
    "sqlalchemy"
    "alembic"
    "celery"
    "redis"
)

for package in "${PYTHON_PACKAGES[@]}"; do
    if grep -q "^$package" backend/requirements.txt 2>/dev/null; then
        check_pass "Python package configured: $package"
    else
        check_warn "Python package not found: $package"
    fi
done

# ============================================================================
# 5. NODE.JS DEPENDENCIES
# ============================================================================
section "Node.js Dependencies"

# Check Node version
if command -v node &> /dev/null; then
    NODE_VERSION=$(node --version | grep -oE '[0-9]+\.[0-9]+')
    if (( $(echo "$NODE_VERSION >= 18.0" | bc -l) )); then
        check_pass "Node.js version: v$NODE_VERSION"
    else
        check_warn "Node.js v$NODE_VERSION found (18.0+ recommended)"
    fi
else
    check_fail "Node.js not installed"
fi

# Check frontend dependencies
if [ -f "frontend/package.json" ]; then
    if grep -q '"next"' frontend/package.json; then
        check_pass "Next.js configured"
    else
        check_fail "Next.js not found in package.json"
    fi
    
    if grep -q '"react"' frontend/package.json; then
        check_pass "React configured"
    else
        check_fail "React not found in package.json"
    fi
fi

# ============================================================================
# 6. SECURITY CHECKS
# ============================================================================
section "Security Checks"

# Check for default passwords
if [ -f ".env.production" ]; then
    if grep -q "password123\|admin123\|test123\|password\|12345" .env.production; then
        check_fail "Weak passwords detected in configuration"
    else
        check_pass "No obvious weak passwords detected"
    fi
fi

# Check SSL configuration
if [ -f "nginx/nginx.production.conf" ]; then
    if grep -q "ssl_protocols.*TLSv1.2.*TLSv1.3" nginx/nginx.production.conf; then
        check_pass "Modern SSL/TLS protocols configured"
    else
        check_warn "SSL/TLS configuration needs review"
    fi
fi

# Check for exposed secrets
if git ls-files | xargs grep -l "sk-[a-zA-Z0-9]\{48\}\|AIza[0-9A-Za-z_-]\{35\}" 2>/dev/null | grep -v ".example"; then
    check_fail "Potential API keys found in repository"
else
    check_pass "No exposed API keys detected"
fi

# ============================================================================
# 7. DATABASE READINESS
# ============================================================================
section "Database Readiness"

# Check for migration files
MIGRATION_COUNT=$(ls backend/alembic/versions/*.py 2>/dev/null | wc -l)
if [ "$MIGRATION_COUNT" -gt 0 ]; then
    check_pass "Database migrations found: $MIGRATION_COUNT files"
else
    check_warn "No database migrations found"
fi

# Check database models
MODEL_COUNT=$(ls backend/models/*.py 2>/dev/null | wc -l)
if [ "$MODEL_COUNT" -gt 0 ]; then
    check_pass "Database models found: $MODEL_COUNT files"
else
    check_fail "No database models found"
fi

# ============================================================================
# 8. API INTEGRATIONS
# ============================================================================
section "API Integration Readiness"

# Check service files
SERVICES=(
    "backend/services/facebook_ads_service.py"
    "backend/services/google_ads_service.py"
    "backend/services/openai_service.py"
    "backend/services/stripe_service.py"
    "backend/services/ghl_service.py"
)

for service in "${SERVICES[@]}"; do
    if [ -f "$service" ]; then
        check_pass "Integration service exists: $(basename $service)"
    else
        check_warn "Integration service missing: $(basename $service)"
    fi
done

# ============================================================================
# 9. MONITORING & LOGGING
# ============================================================================
section "Monitoring & Logging"

# Check monitoring configuration
if [ -f "backend/core/monitoring.py" ]; then
    check_pass "Monitoring module configured"
else
    check_warn "Monitoring module not found"
fi

# Check logging configuration
if grep -q "logging" backend/main.py 2>/dev/null; then
    check_pass "Logging configured in main application"
else
    check_warn "Logging configuration not found"
fi

# ============================================================================
# 10. DEPLOYMENT SCRIPTS
# ============================================================================
section "Deployment Scripts"

# Check script permissions
SCRIPTS=(
    "deploy-production.sh"
    "quick-deploy.sh"
    "scripts/backup.sh"
)

for script in "${SCRIPTS[@]}"; do
    if [ -f "$script" ]; then
        if [ -x "$script" ]; then
            check_pass "Script is executable: $script"
        else
            check_warn "Script not executable: $script (run: chmod +x $script)"
        fi
    else
        check_warn "Script not found: $script"
    fi
done

# ============================================================================
# 11. AGENT SYSTEM CHECK
# ============================================================================
section "AI Agent System (48 Agents)"

# Check critical agents
CRITICAL_AGENTS=(
    "autonomous_marketing_system"
    "marketing_crew"
    "marketing_crew_v2"
    "facebook_ads_agent"
    "google_ads_agent"
    "email_marketing_agent"
)

for agent in "${CRITICAL_AGENTS[@]}"; do
    if [ -f "backend/agents/${agent}.py" ]; then
        if grep -q "class.*Agent\|async def.*process" "backend/agents/${agent}.py"; then
            check_pass "Critical agent implemented: $agent"
        else
            check_warn "Critical agent needs review: $agent"
        fi
    else
        check_fail "Critical agent missing: $agent"
    fi
done

# ============================================================================
# 12. PERFORMANCE OPTIMIZATION
# ============================================================================
section "Performance Optimization"

# Check for caching configuration
if grep -q "redis\|cache" backend/core/*.py 2>/dev/null; then
    check_pass "Caching system configured"
else
    check_warn "Caching system not configured"
fi

# Check for async implementation
ASYNC_COUNT=$(grep -r "async def" backend/ 2>/dev/null | wc -l)
if [ "$ASYNC_COUNT" -gt 50 ]; then
    check_pass "Async operations implemented: $ASYNC_COUNT functions"
else
    check_warn "Limited async implementation: $ASYNC_COUNT functions"
fi

# ============================================================================
# FINAL REPORT
# ============================================================================
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo -e "${BLUE}📊 PRODUCTION READINESS REPORT${NC}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "Total Checks: $TOTAL_CHECKS"
echo -e "${GREEN}Passed:${NC} $PASSED_CHECKS"
echo -e "${YELLOW}Warnings:${NC} $WARNINGS"
echo -e "${RED}Failed:${NC} $FAILURES"
echo ""

# Calculate readiness score
SCORE=$((PASSED_CHECKS * 100 / TOTAL_CHECKS))

if [ "$SCORE" -ge 90 ]; then
    echo -e "${GREEN}🎉 PRODUCTION READY!${NC} (Score: ${SCORE}%)"
    echo "Your platform is ready for production deployment."
elif [ "$SCORE" -ge 70 ]; then
    echo -e "${YELLOW}⚠️  ALMOST READY${NC} (Score: ${SCORE}%)"
    echo "Address the warnings above before deploying to production."
else
    echo -e "${RED}❌ NOT READY${NC} (Score: ${SCORE}%)"
    echo "Critical issues must be resolved before production deployment."
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Provide next steps based on score
if [ "$FAILURES" -gt 0 ]; then
    echo ""
    echo "🔧 Required Actions:"
    echo "1. Fix all failed checks (❌) immediately"
    echo "2. Review and address warnings (⚠️)"
    echo "3. Run this check again after fixes"
fi

if [ "$WARNINGS" -gt 0 ] && [ "$FAILURES" -eq 0 ]; then
    echo ""
    echo "📝 Recommended Actions:"
    echo "1. Address warning items for optimal deployment"
    echo "2. Configure missing API keys in .env.production"
    echo "3. Review security configurations"
fi

if [ "$SCORE" -ge 90 ]; then
    echo ""
    echo "🚀 Ready to Deploy!"
    echo "1. Run: ./quick-deploy.sh your-domain.com admin@your-domain.com"
    echo "2. Or follow: PRODUCTION_DEPLOYMENT_CHECKLIST.md"
    echo "3. Monitor deployment: docker-compose -f docker-compose.production.yml logs -f"
fi

echo ""
echo "For detailed deployment instructions, see:"
echo "📚 PRODUCTION_DEPLOYMENT_CHECKLIST.md"
echo ""

exit $((FAILURES > 0 ? 1 : 0))