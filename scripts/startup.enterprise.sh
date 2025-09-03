#!/bin/bash

# ENTERPRISE DOMINATION STARTUP SCRIPT
# Ultimate reliability and performance for 1000+ law firms
# Built for 99.99% uptime guarantee

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Logging function
log() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')] $1${NC}"
}

warn() {
    echo -e "${YELLOW}[$(date +'%Y-%m-%d %H:%M:%S')] WARNING: $1${NC}"
}

error() {
    echo -e "${RED}[$(date +'%Y-%m-%d %H:%M:%S')] ERROR: $1${NC}"
}

info() {
    echo -e "${BLUE}[$(date +'%Y-%m-%d %H:%M:%S')] $1${NC}"
}

# Banner
echo -e "${PURPLE}"
cat << "EOF"
██╗  ██╗ ██████╗ ██████╗  ██████╗ ███████╗
██║  ██║██╔═══██╗██╔══██╗██╔═══██╗██╔════╝
███████║██║   ██║██║  ██║██║   ██║███████╗
██╔══██║██║   ██║██║  ██║██║   ██║╚════██║
██║  ██║╚██████╔╝██████╔╝╚██████╔╝███████║
╚═╝  ╚═╝ ╚═════╝ ╚═════╝  ╚═════╝ ╚══════╝

ENTERPRISE DOMINATION PLATFORM
🚀 Starting Ultimate Law Firm Marketing Infrastructure
🎯 Built for 1000+ Law Firms | Sub-500ms Response Times | 99.99% Uptime
EOF
echo -e "${NC}"

log "🚀 HODOS Enterprise Platform Initializing..."

# Environment validation
log "📋 Validating Enterprise Environment..."

# Check required environment variables
REQUIRED_VARS=(
    "ENVIRONMENT"
    "DATABASE_URL" 
    "REDIS_URL"
    "SECRET_KEY"
    "OPENAI_API_KEY"
)

for var in "${REQUIRED_VARS[@]}"; do
    if [[ -z "${!var:-}" ]]; then
        error "Required environment variable $var is not set"
        exit 1
    fi
done

log "✅ Environment validation passed"

# System resource checks
log "🔍 Performing System Health Checks..."

# Check memory
TOTAL_MEM=$(free -m | awk 'NR==2{printf "%.1f", $2/1024}')
if (( $(echo "$TOTAL_MEM < 4.0" | bc -l) )); then
    warn "Low memory detected: ${TOTAL_MEM}GB (recommended: 8GB+)"
fi

# Check disk space
DISK_USAGE=$(df -h / | awk 'NR==2 {print $5}' | sed 's/%//')
if [[ $DISK_USAGE -gt 80 ]]; then
    warn "High disk usage: ${DISK_USAGE}%"
fi

# Check CPU cores
CPU_CORES=$(nproc)
if [[ $CPU_CORES -lt 4 ]]; then
    warn "Limited CPU cores: ${CPU_CORES} (recommended: 8+)"
fi

log "💾 Memory: ${TOTAL_MEM}GB | 💿 Disk: ${DISK_USAGE}% used | 🔧 CPU: ${CPU_CORES} cores"

# Database connectivity check
log "🗄️ Checking Database Connectivity..."
python3 -c "
import asyncio
import sys
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text

async def check_db():
    try:
        engine = create_async_engine('$DATABASE_URL', echo=False)
        async with engine.connect() as conn:
            result = await conn.execute(text('SELECT 1'))
            await conn.commit()
        await engine.dispose()
        print('✅ Database connection successful')
    except Exception as e:
        print(f'❌ Database connection failed: {e}')
        sys.exit(1)

asyncio.run(check_db())
" || { error "Database connection failed"; exit 1; }

# Redis connectivity check
log "🔴 Checking Redis Connectivity..."
python3 -c "
import redis
import sys
import os

try:
    redis_url = os.environ.get('REDIS_URL', 'redis://localhost:6379')
    r = redis.from_url(redis_url)
    r.ping()
    print('✅ Redis connection successful')
except Exception as e:
    print(f'❌ Redis connection failed: {e}')
    sys.exit(1)
" || { error "Redis connection failed"; exit 1; }

# Initialize application directories
log "📁 Setting up Application Directories..."
mkdir -p /app/logs/{api,agents,celery,monitoring,security}
mkdir -p /app/cache/{redis,local,sessions}
mkdir -p /app/uploads/{temp,processed,secure}
mkdir -p /app/static/{generated,assets}

# Set proper permissions
chown -R appuser:appuser /app/logs /app/cache /app/uploads /app/static
chmod -R 755 /app/logs /app/cache /app/uploads /app/static

log "✅ Directory structure initialized"

# Performance optimizations
log "⚡ Applying Performance Optimizations..."

# Set kernel parameters for high performance
if [[ -w /proc/sys/net/core/somaxconn ]]; then
    echo 65535 > /proc/sys/net/core/somaxconn 2>/dev/null || warn "Could not set somaxconn"
fi

if [[ -w /proc/sys/net/ipv4/tcp_max_syn_backlog ]]; then
    echo 65535 > /proc/sys/net/ipv4/tcp_max_syn_backlog 2>/dev/null || warn "Could not set tcp_max_syn_backlog"
fi

# Set file descriptor limits
ulimit -n 65536 2>/dev/null || warn "Could not set file descriptor limit"

log "⚡ Performance optimizations applied"

# Security initialization
log "🛡️ Initializing Enterprise Security..."

# Generate secure session keys if not provided
if [[ -z "${SESSION_SECRET_KEY:-}" ]]; then
    export SESSION_SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_urlsafe(32))")
    warn "Generated runtime session key (set SESSION_SECRET_KEY for persistence)"
fi

# Security headers validation
if [[ "$ENVIRONMENT" == "production" ]]; then
    if [[ -z "${SECURITY_CSP_REPORT_URI:-}" ]]; then
        warn "CSP reporting URI not set for production"
    fi
    
    if [[ "${DEBUG:-false}" == "true" ]]; then
        error "DEBUG mode enabled in production environment"
        exit 1
    fi
fi

log "🛡️ Security initialization complete"

# Application pre-flight checks
log "🔍 Running Application Pre-flight Checks..."

# Check Python dependencies
python3 -c "
import sys
required_packages = [
    'fastapi', 'uvicorn', 'sqlalchemy', 'redis', 'celery', 
    'pydantic', 'openai', 'prometheus_client', 'structlog'
]

missing = []
for package in required_packages:
    try:
        __import__(package.replace('-', '_'))
    except ImportError:
        missing.append(package)

if missing:
    print(f'❌ Missing packages: {missing}')
    sys.exit(1)
else:
    print('✅ All required packages available')
"

# Validate configuration
python3 -c "
from core.config_secure import settings
try:
    # Validate critical settings
    assert settings.SECRET_KEY, 'SECRET_KEY not set'
    assert settings.DATABASE_URL, 'DATABASE_URL not set'
    assert settings.REDIS_URL, 'REDIS_URL not set'
    
    if settings.ENVIRONMENT == 'production':
        assert settings.OPENAI_API_KEY, 'OPENAI_API_KEY required for production'
        assert not settings.DEBUG, 'DEBUG must be False in production'
    
    print('✅ Configuration validation passed')
except Exception as e:
    print(f'❌ Configuration validation failed: {e}')
    sys.exit(1)
"

log "✅ Pre-flight checks completed successfully"

# Initialize monitoring
log "📊 Initializing Enterprise Monitoring..."

# Start Prometheus metrics endpoint
export PROMETHEUS_MULTIPROC_DIR=/tmp/prometheus_multiproc_dir
mkdir -p $PROMETHEUS_MULTIPROC_DIR
rm -rf $PROMETHEUS_MULTIPROC_DIR/*

# Initialize structured logging
export STRUCTLOG_CONFIGURE=true
export LOG_LEVEL=${LOG_LEVEL:-INFO}

log "📊 Monitoring systems initialized"

# Database migrations and optimizations
log "🗄️ Running Database Optimizations..."

# Run Alembic migrations
python3 -c "
import asyncio
from alembic.config import Config
from alembic import command
import os

try:
    if os.path.exists('/app/alembic.ini'):
        alembic_cfg = Config('/app/alembic.ini')
        command.upgrade(alembic_cfg, 'head')
        print('✅ Database migrations completed')
    else:
        print('⚠️ No alembic.ini found, skipping migrations')
except Exception as e:
    print(f'❌ Migration failed: {e}')
    # Don't exit on migration failure in case of first run
"

log "🗄️ Database preparation completed"

# Cache warming
log "🔥 Warming Application Cache..."

# Pre-load critical data
python3 -c "
import asyncio
from core.caching import cache_manager

async def warm_cache():
    try:
        # Warm up critical caches
        await cache_manager.initialize()
        print('✅ Cache warming completed')
    except Exception as e:
        print(f'⚠️ Cache warming failed: {e}')

asyncio.run(warm_cache())
" 2>/dev/null || warn "Cache warming skipped (cache_manager not available)"

# Health check endpoint preparation
log "🏥 Preparing Health Check Systems..."

# Create health check script
cat > /tmp/health_check.py << 'EOF'
#!/usr/bin/env python3
import asyncio
import aiohttp
import sys
import os

async def health_check():
    try:
        timeout = aiohttp.ClientTimeout(total=5)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get('http://localhost:8001/health') as response:
                if response.status == 200:
                    data = await response.json()
                    print(f"✅ Health check passed: {data}")
                    return True
                else:
                    print(f"❌ Health check failed: HTTP {response.status}")
                    return False
    except Exception as e:
        print(f"❌ Health check failed: {e}")
        return False

if __name__ == "__main__":
    result = asyncio.run(health_check())
    sys.exit(0 if result else 1)
EOF

chmod +x /tmp/health_check.py

log "🏥 Health check systems ready"

# Final startup message
log "🎯 Starting HODOS Enterprise Application..."

info "Configuration Summary:"
info "  📍 Environment: $ENVIRONMENT"
info "  🗄️  Database: ${DATABASE_URL%%\?*}"  # Hide query params
info "  🔴 Redis: ${REDIS_URL%%\?*}"
info "  🔧 Workers: ${WORKER_PROCESSES:-auto}"
info "  ⚡ Max Connections: ${WORKER_CONNECTIONS:-2000}"
info "  📊 Monitoring: Enabled"
info "  🛡️  Security: Enterprise Grade"

# Start Supervisor to manage all processes
log "🚀 Launching Enterprise Process Manager..."

# Export all environment variables for supervisor
env | grep -E '^(ENVIRONMENT|DATABASE_URL|REDIS_URL|SECRET_KEY|OPENAI_API_KEY|WORKER_|LOG_LEVEL)=' > /tmp/enterprise.env

# Start supervisor with enterprise configuration
exec /usr/bin/supervisord -c /etc/supervisor/conf.d/supervisord.conf -n