#!/bin/bash

# HODOS Marketing Platform - Production Deployment Script
# This script handles complete production deployment with security hardening,
# health checks, SSL setup, and backup configuration.

set -euo pipefail  # Exit on error, undefined vars, pipe failures
IFS=$'\n\t'       # Secure Internal Field Separator

# =============================================================================
# CONFIGURATION
# =============================================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_NAME="hodos-marketing"
COMPOSE_FILE="docker-compose.production.yml"
ENV_FILE=".env.production"
BACKUP_DIR="/opt/hodos-marketing/backups"
DATA_DIR="/opt/hodos-marketing/data"
LOGS_DIR="/opt/hodos-marketing/logs"
UPLOADS_DIR="/opt/hodos-marketing/uploads"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

log() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')] $1${NC}"
}

warn() {
    echo -e "${YELLOW}[$(date +'%Y-%m-%d %H:%M:%S')] WARNING: $1${NC}" >&2
}

error() {
    echo -e "${RED}[$(date +'%Y-%m-%d %H:%M:%S')] ERROR: $1${NC}" >&2
}

fatal() {
    error "$1"
    exit 1
}

check_command() {
    if ! command -v "$1" &> /dev/null; then
        fatal "$1 is required but not installed. Please install it first."
    fi
}

check_file() {
    if [[ ! -f "$1" ]]; then
        fatal "Required file not found: $1"
    fi
}

check_directory() {
    if [[ ! -d "$1" ]]; then
        fatal "Required directory not found: $1"
    fi
}

create_directory() {
    if [[ ! -d "$1" ]]; then
        log "Creating directory: $1"
        sudo mkdir -p "$1"
        sudo chown $(whoami):$(whoami) "$1"
        sudo chmod 755 "$1"
    fi
}

# =============================================================================
# PREREQUISITES CHECK
# =============================================================================

check_prerequisites() {
    log "Checking prerequisites..."
    
    # Check required commands
    check_command "docker"
    check_command "docker-compose"
    check_command "curl"
    check_command "openssl"
    check_command "jq"
    
    # Check Docker daemon
    if ! docker info &> /dev/null; then
        fatal "Docker daemon is not running. Please start Docker first."
    fi
    
    # Check if we're in the project directory
    check_file "backend/main.py"
    check_file "frontend/package.json"
    check_file "$COMPOSE_FILE"
    
    # Check if running as root (not recommended)
    if [[ $EUID -eq 0 ]]; then
        warn "Running as root is not recommended for security reasons"
    fi
    
    log "Prerequisites check passed ✅"
}

# =============================================================================
# ENVIRONMENT SETUP
# =============================================================================

setup_environment() {
    log "Setting up production environment..."
    
    # Create necessary directories
    create_directory "$DATA_DIR"
    create_directory "$DATA_DIR/postgres"
    create_directory "$DATA_DIR/redis"
    create_directory "$DATA_DIR/prometheus"
    create_directory "$DATA_DIR/grafana"
    create_directory "$BACKUP_DIR"
    create_directory "$BACKUP_DIR/postgres"
    create_directory "$LOGS_DIR"
    create_directory "$LOGS_DIR/nginx"
    create_directory "$UPLOADS_DIR"
    
    # Create config directories
    create_directory "config"
    create_directory "monitoring"
    create_directory "scripts"
    
    # Check if .env.production exists
    if [[ ! -f "$ENV_FILE" ]]; then
        if [[ -f ".env.production.example" ]]; then
            log "Copying .env.production.example to $ENV_FILE"
            cp .env.production.example "$ENV_FILE"
            warn "Please edit $ENV_FILE with your production values before continuing"
            warn "Press Enter after you've configured the environment file..."
            read -r
        else
            fatal ".env.production.example not found. Please create it first."
        fi
    fi
    
    # Source environment variables
    if [[ -f "$ENV_FILE" ]]; then
        set -o allexport
        source "$ENV_FILE"
        set +o allexport
    fi
    
    log "Environment setup completed ✅"
}

# =============================================================================
# SECURITY HARDENING
# =============================================================================

generate_secrets() {
    log "Generating security secrets..."
    
    # Generate secrets directory
    create_directory "secrets"
    
    # Generate random passwords if not set
    if [[ -z "${POSTGRES_PASSWORD:-}" ]]; then
        POSTGRES_PASSWORD=$(openssl rand -base64 32)
        echo "POSTGRES_PASSWORD=$POSTGRES_PASSWORD" >> "$ENV_FILE"
    fi
    
    if [[ -z "${REDIS_PASSWORD:-}" ]]; then
        REDIS_PASSWORD=$(openssl rand -base64 32)
        echo "REDIS_PASSWORD=$REDIS_PASSWORD" >> "$ENV_FILE"
    fi
    
    if [[ -z "${SECRET_KEY:-}" ]]; then
        SECRET_KEY=$(openssl rand -base64 64)
        echo "SECRET_KEY=$SECRET_KEY" >> "$ENV_FILE"
    fi
    
    if [[ -z "${JWT_SECRET_KEY:-}" ]]; then
        JWT_SECRET_KEY=$(openssl rand -base64 64)
        echo "JWT_SECRET_KEY=$JWT_SECRET_KEY" >> "$ENV_FILE"
    fi
    
    # Generate Grafana admin password if not set
    if [[ -z "${GRAFANA_ADMIN_PASSWORD:-}" ]]; then
        GRAFANA_ADMIN_PASSWORD=$(openssl rand -base64 16)
        echo "GRAFANA_ADMIN_PASSWORD=$GRAFANA_ADMIN_PASSWORD" >> "$ENV_FILE"
    fi
    
    # Generate Flower credentials if not set
    if [[ -z "${FLOWER_USER:-}" ]]; then
        echo "FLOWER_USER=admin" >> "$ENV_FILE"
    fi
    
    if [[ -z "${FLOWER_PASSWORD:-}" ]]; then
        FLOWER_PASSWORD=$(openssl rand -base64 16)
        echo "FLOWER_PASSWORD=$FLOWER_PASSWORD" >> "$ENV_FILE"
    fi
    
    log "Security secrets generated ✅"
}

setup_ssl() {
    log "Setting up SSL/TLS configuration..."
    
    create_directory "nginx/ssl"
    create_directory "nginx/dhparam"
    
    # Generate DH parameters if not exists
    if [[ ! -f "nginx/dhparam/dhparam.pem" ]]; then
        log "Generating DH parameters (this may take a while)..."
        openssl dhparam -out nginx/dhparam/dhparam.pem 4096
    fi
    
    # Check for SSL certificates
    if [[ ! -f "nginx/ssl/cert.pem" ]] || [[ ! -f "nginx/ssl/private.key" ]]; then
        warn "SSL certificates not found. You need to:"
        warn "1. Obtain SSL certificates from Let's Encrypt or your CA"
        warn "2. Place cert.pem and private.key in nginx/ssl/"
        warn "3. For Let's Encrypt, run: ./scripts/setup-letsencrypt.sh"
        
        # Generate self-signed certificates for testing
        log "Generating self-signed certificates for testing..."
        openssl req -x509 -nodes -days 365 -newkey rsa:4096 \
            -keyout nginx/ssl/private.key \
            -out nginx/ssl/cert.pem \
            -subj "/C=US/ST=State/L=City/O=Organization/OU=OrgUnit/CN=localhost"
        
        warn "Self-signed certificates generated. Replace with proper certificates for production!"
    fi
    
    log "SSL/TLS setup completed ✅"
}

# =============================================================================
# CONFIGURATION FILES
# =============================================================================

create_configs() {
    log "Creating configuration files..."
    
    # PostgreSQL configuration
    cat > config/postgresql.conf << 'EOF'
# PostgreSQL Production Configuration
listen_addresses = '*'
port = 5432
max_connections = 200
shared_buffers = 256MB
effective_cache_size = 1GB
maintenance_work_mem = 64MB
checkpoint_completion_target = 0.9
wal_buffers = 16MB
default_statistics_target = 100
random_page_cost = 1.1
effective_io_concurrency = 200
work_mem = 4MB
min_wal_size = 1GB
max_wal_size = 4GB
max_worker_processes = 8
max_parallel_workers_per_gather = 2
max_parallel_workers = 8
max_parallel_maintenance_workers = 2

# Logging
log_destination = 'stderr'
logging_collector = on
log_directory = 'log'
log_filename = 'postgresql-%a.log'
log_truncate_on_rotation = on
log_rotation_age = 1d
log_rotation_size = 100MB
log_min_duration_statement = 1000
log_checkpoints = on
log_connections = on
log_disconnections = on
log_lock_waits = on
log_temp_files = 0

# Security
ssl = off
password_encryption = scram-sha-256
EOF

    # Redis configuration
    cat > config/redis.conf << 'EOF'
# Redis Production Configuration
bind 127.0.0.1
port 6379
tcp-backlog 511
timeout 300
tcp-keepalive 60
daemonize no
supervised no
pidfile /var/run/redis_6379.pid
loglevel notice
databases 16
save 900 1
save 300 10
save 60 10000
stop-writes-on-bgsave-error yes
rdbcompression yes
rdbchecksum yes
dbfilename dump.rdb
dir /data
maxmemory 1gb
maxmemory-policy allkeys-lru
appendonly yes
appendfilename "appendonly.aof"
appendfsync everysec
no-appendfsync-on-rewrite no
auto-aof-rewrite-percentage 100
auto-aof-rewrite-min-size 64mb
aof-load-truncated yes
lua-time-limit 5000
slowlog-log-slower-than 10000
slowlog-max-len 128
EOF

    # Nginx production configuration
    cat > nginx/nginx.production.conf << 'EOF'
user nginx;
worker_processes auto;
error_log /var/log/nginx/error.log notice;
pid /var/run/nginx.pid;

events {
    worker_connections 4096;
    use epoll;
    multi_accept on;
}

http {
    include       /etc/nginx/mime.types;
    default_type  application/octet-stream;

    # Logging
    log_format main '$remote_addr - $remote_user [$time_local] "$request" '
                    '$status $body_bytes_sent "$http_referer" '
                    '"$http_user_agent" "$http_x_forwarded_for" '
                    'rt=$request_time uct="$upstream_connect_time" '
                    'uht="$upstream_header_time" urt="$upstream_response_time"';

    access_log /var/log/nginx/access.log main;

    # Performance
    sendfile on;
    tcp_nopush on;
    tcp_nodelay on;
    keepalive_timeout 65;
    types_hash_max_size 2048;
    client_max_body_size 100M;
    client_body_timeout 60s;
    client_header_timeout 60s;
    send_timeout 60s;

    # Security Headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;
    add_header Content-Security-Policy "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; font-src 'self' data:; connect-src 'self' wss:; frame-ancestors 'none';" always;
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;
    add_header Permissions-Policy "geolocation=(), microphone=(), camera=()" always;

    # Hide server version
    server_tokens off;

    # Gzip compression
    gzip on;
    gzip_vary on;
    gzip_proxied any;
    gzip_comp_level 6;
    gzip_types
        text/plain
        text/css
        text/xml
        text/javascript
        application/json
        application/javascript
        application/xml+rss
        application/rss+xml
        application/atom+xml
        image/svg+xml;

    # Rate limiting
    limit_req_zone $binary_remote_addr zone=api_limit:10m rate=100r/m;
    limit_req_zone $binary_remote_addr zone=auth_limit:10m rate=10r/m;
    limit_req_zone $binary_remote_addr zone=upload_limit:10m rate=5r/m;

    # Connection limiting
    limit_conn_zone $binary_remote_addr zone=conn_limit:10m;
    limit_conn conn_limit 10;

    # Upstream servers
    upstream backend {
        least_conn;
        server backend:8001 max_fails=3 fail_timeout=30s;
        keepalive 32;
    }

    upstream frontend {
        least_conn;
        server frontend:3000 max_fails=3 fail_timeout=30s;
        keepalive 32;
    }

    upstream ai_agents {
        server ai-agents:7860 max_fails=3 fail_timeout=30s;
        keepalive 16;
    }

    upstream flower {
        server flower:5555 max_fails=3 fail_timeout=30s;
        keepalive 8;
    }

    upstream grafana {
        server grafana:3000 max_fails=3 fail_timeout=30s;
        keepalive 8;
    }

    # Cache settings
    proxy_cache_path /var/cache/nginx levels=1:2 keys_zone=app_cache:10m max_size=1g inactive=60m use_temp_path=off;

    # Include server configurations
    include /etc/nginx/conf.d/*.conf;
}
EOF

    # Prometheus configuration
    mkdir -p monitoring
    cat > monitoring/prometheus.yml << 'EOF'
global:
  scrape_interval: 15s
  evaluation_interval: 15s

rule_files:
  - "rules/*.yml"

alerting:
  alertmanagers:
    - static_configs:
        - targets: []

scrape_configs:
  - job_name: 'prometheus'
    static_configs:
      - targets: ['localhost:9090']

  - job_name: 'nginx'
    static_configs:
      - targets: ['nginx:80']
    metrics_path: /metrics
    scrape_interval: 30s

  - job_name: 'backend'
    static_configs:
      - targets: ['backend:8001']
    metrics_path: /metrics
    scrape_interval: 15s

  - job_name: 'postgres'
    static_configs:
      - targets: ['postgres:5432']
    scrape_interval: 30s

  - job_name: 'redis'
    static_configs:
      - targets: ['redis:6379']
    scrape_interval: 30s
EOF

    log "Configuration files created ✅"
}

# =============================================================================
# BACKUP SCRIPTS
# =============================================================================

create_backup_scripts() {
    log "Creating backup scripts..."
    
    # PostgreSQL backup script
    cat > scripts/postgres-backup.sh << 'EOF'
#!/bin/bash
set -euo pipefail

BACKUP_DIR="/backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="postgres_backup_${TIMESTAMP}.sql.gz"

# Create backup
pg_dump -h postgres -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" | gzip > "${BACKUP_DIR}/${BACKUP_FILE}"

# Remove backups older than 30 days
find "${BACKUP_DIR}" -name "postgres_backup_*.sql.gz" -mtime +30 -delete

echo "Backup completed: ${BACKUP_FILE}"
EOF

    chmod +x scripts/postgres-backup.sh

    # System backup script
    cat > scripts/system-backup.sh << 'EOF'
#!/bin/bash
set -euo pipefail

BACKUP_BASE="/opt/hodos-marketing/backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="${BACKUP_BASE}/system_${TIMESTAMP}"

# Create backup directory
mkdir -p "${BACKUP_DIR}"

# Backup configurations
cp -r nginx/ "${BACKUP_DIR}/"
cp -r config/ "${BACKUP_DIR}/"
cp -r monitoring/ "${BACKUP_DIR}/"
cp .env.production "${BACKUP_DIR}/"
cp docker-compose.production.yml "${BACKUP_DIR}/"

# Create tar archive
tar -czf "${BACKUP_BASE}/system_backup_${TIMESTAMP}.tar.gz" -C "${BACKUP_DIR}" .

# Remove temporary directory
rm -rf "${BACKUP_DIR}"

# Remove backups older than 7 days
find "${BACKUP_BASE}" -name "system_backup_*.tar.gz" -mtime +7 -delete

echo "System backup completed: system_backup_${TIMESTAMP}.tar.gz"
EOF

    chmod +x scripts/system-backup.sh

    log "Backup scripts created ✅"
}

# =============================================================================
# NGINX CONFIGURATION
# =============================================================================

create_nginx_server_config() {
    log "Creating Nginx server configuration..."
    
    # Production server configuration
    cat > nginx/conf.d/production.conf << 'EOF'
# HTTP to HTTPS redirect
server {
    listen 80;
    server_name _;
    return 301 https://$host$request_uri;
}

# Main HTTPS server
server {
    listen 443 ssl http2;
    server_name your-domain.com www.your-domain.com;
    
    # SSL Configuration
    ssl_certificate /etc/nginx/ssl/cert.pem;
    ssl_certificate_key /etc/nginx/ssl/private.key;
    ssl_dhparam /etc/nginx/dhparam/dhparam.pem;
    
    # SSL Settings
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-RSA-AES256-GCM-SHA384:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-RSA-AES256-SHA384:ECDHE-RSA-AES128-SHA256;
    ssl_prefer_server_ciphers off;
    ssl_session_timeout 1d;
    ssl_session_cache shared:SSL:10m;
    ssl_stapling on;
    ssl_stapling_verify on;
    
    # Security headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;
    
    # Rate limiting
    limit_req zone=api_limit burst=20 nodelay;
    
    # Frontend
    location / {
        proxy_pass http://frontend;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_cache_bypass $http_upgrade;
        proxy_read_timeout 86400;
    }
    
    # Backend API
    location /api {
        limit_req zone=api_limit burst=50 nodelay;
        proxy_pass http://backend;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 300;
        proxy_connect_timeout 60;
        proxy_send_timeout 300;
    }
    
    # WebSocket
    location /ws {
        proxy_pass http://backend;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 86400;
    }
    
    # AI Agents UI (protected)
    location /ai {
        auth_basic "AI Agents Access";
        auth_basic_user_file /etc/nginx/.htpasswd;
        proxy_pass http://ai_agents;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
    
    # Flower (Celery monitoring) - protected
    location /flower {
        auth_basic "Flower Access";
        auth_basic_user_file /etc/nginx/.htpasswd;
        proxy_pass http://flower;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        rewrite ^/flower/?(.*)$ /$1 break;
    }
    
    # Grafana (monitoring) - protected
    location /grafana/ {
        auth_basic "Grafana Access";
        auth_basic_user_file /etc/nginx/.htpasswd;
        proxy_pass http://grafana/;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
    
    # Health check endpoint
    location /health {
        access_log off;
        return 200 "healthy\n";
        add_header Content-Type text/plain;
    }
    
    # File uploads (with size limit and rate limiting)
    location /api/upload {
        limit_req zone=upload_limit burst=5 nodelay;
        client_max_body_size 100M;
        proxy_pass http://backend;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 600;
        proxy_connect_timeout 60;
        proxy_send_timeout 600;
    }
    
    # Static files caching
    location /static {
        alias /usr/share/nginx/html/static;
        expires 1y;
        add_header Cache-Control "public, immutable";
        access_log off;
    }
    
    # Security: Block access to sensitive files
    location ~ /\. {
        deny all;
        access_log off;
        log_not_found off;
    }
    
    location ~ ^/(\.env|docker-compose|Dockerfile) {
        deny all;
        access_log off;
        log_not_found off;
    }
}
EOF

    log "Nginx server configuration created ✅"
}

# =============================================================================
# DOCKER BUILD AND DEPLOYMENT
# =============================================================================

build_images() {
    log "Building Docker images..."
    
    # Clean up old images
    log "Cleaning up old Docker images..."
    docker system prune -f
    
    # Build images with caching
    log "Building backend image..."
    docker-compose -f "$COMPOSE_FILE" build --parallel backend
    
    log "Building frontend image..."
    docker-compose -f "$COMPOSE_FILE" build --parallel frontend
    
    log "Building AI agents image..."
    docker-compose -f "$COMPOSE_FILE" build --parallel ai-agents
    
    log "Docker images built successfully ✅"
}

run_migrations() {
    log "Running database migrations..."
    
    # Start only database first
    docker-compose -f "$COMPOSE_FILE" up -d postgres redis
    
    # Wait for database to be ready
    log "Waiting for database to be ready..."
    timeout=60
    while ! docker-compose -f "$COMPOSE_FILE" exec -T postgres pg_isready -U "${POSTGRES_USER}" -d "${POSTGRES_DB}"; do
        timeout=$((timeout - 1))
        if [[ $timeout -eq 0 ]]; then
            fatal "Database failed to start within 60 seconds"
        fi
        sleep 1
    done
    
    # Run migrations
    log "Running Alembic migrations..."
    docker-compose -f "$COMPOSE_FILE" run --rm backend alembic upgrade head
    
    log "Database migrations completed ✅"
}

deploy_services() {
    log "Deploying services..."
    
    # Deploy all services
    docker-compose -f "$COMPOSE_FILE" up -d
    
    # Wait for services to be healthy
    log "Waiting for services to be healthy..."
    
    services=("backend" "frontend" "postgres" "redis" "nginx")
    for service in "${services[@]}"; do
        log "Checking health of $service..."
        timeout=120
        while [[ $timeout -gt 0 ]]; do
            if docker-compose -f "$COMPOSE_FILE" ps "$service" | grep -q "healthy\|Up"; then
                log "$service is healthy ✅"
                break
            fi
            timeout=$((timeout - 1))
            if [[ $timeout -eq 0 ]]; then
                warn "$service failed to become healthy within 120 seconds"
                docker-compose -f "$COMPOSE_FILE" logs "$service"
            fi
            sleep 1
        done
    done
    
    log "Services deployment completed ✅"
}

# =============================================================================
# HEALTH CHECKS
# =============================================================================

run_health_checks() {
    log "Running comprehensive health checks..."
    
    # Backend API health check
    log "Checking backend API..."
    if curl -sf "http://localhost:8001/health" > /dev/null; then
        log "Backend API is healthy ✅"
    else
        warn "Backend API health check failed"
    fi
    
    # Frontend health check
    log "Checking frontend..."
    if curl -sf "http://localhost:3000/api/health" > /dev/null; then
        log "Frontend is healthy ✅"
    else
        warn "Frontend health check failed"
    fi
    
    # Database connectivity
    log "Checking database connectivity..."
    if docker-compose -f "$COMPOSE_FILE" exec -T postgres pg_isready -U "${POSTGRES_USER}" -d "${POSTGRES_DB}"; then
        log "Database is healthy ✅"
    else
        warn "Database health check failed"
    fi
    
    # Redis connectivity
    log "Checking Redis connectivity..."
    if docker-compose -f "$COMPOSE_FILE" exec -T redis redis-cli --auth "${REDIS_PASSWORD}" ping | grep -q "PONG"; then
        log "Redis is healthy ✅"
    else
        warn "Redis health check failed"
    fi
    
    # SSL certificate check (if HTTPS is enabled)
    if [[ "${SSL_ENABLED:-false}" == "true" ]]; then
        log "Checking SSL certificate..."
        if openssl s_client -connect localhost:443 -servername localhost < /dev/null 2>/dev/null | openssl x509 -noout -text | grep -q "Subject:"; then
            log "SSL certificate is valid ✅"
        else
            warn "SSL certificate check failed"
        fi
    fi
    
    log "Health checks completed ✅"
}

# =============================================================================
# MONITORING SETUP
# =============================================================================

setup_monitoring() {
    log "Setting up monitoring and alerting..."
    
    # Create Grafana dashboard configurations
    mkdir -p monitoring/grafana/provisioning/dashboards
    mkdir -p monitoring/grafana/provisioning/datasources
    mkdir -p monitoring/grafana/dashboards
    
    # Grafana datasource configuration
    cat > monitoring/grafana/provisioning/datasources/prometheus.yml << 'EOF'
apiVersion: 1

datasources:
  - name: Prometheus
    type: prometheus
    access: proxy
    url: http://prometheus:9090
    isDefault: true
    editable: true
EOF

    # Grafana dashboard provisioning
    cat > monitoring/grafana/provisioning/dashboards/dashboard.yml << 'EOF'
apiVersion: 1

providers:
  - name: 'default'
    orgId: 1
    folder: ''
    type: file
    disableDeletion: false
    updateIntervalSeconds: 10
    allowUiUpdates: true
    options:
      path: /var/lib/grafana/dashboards
EOF

    log "Monitoring setup completed ✅"
}

# =============================================================================
# SYSTEMD SERVICE
# =============================================================================

setup_systemd_service() {
    log "Setting up systemd service..."
    
    cat > "/tmp/${PROJECT_NAME}.service" << EOF
[Unit]
Description=HODOS Marketing Platform
After=docker.service
Requires=docker.service

[Service]
Type=oneshot
RemainAfterExit=true
WorkingDirectory=$(pwd)
ExecStart=/usr/bin/docker-compose -f $COMPOSE_FILE up -d
ExecStop=/usr/bin/docker-compose -f $COMPOSE_FILE down
ExecReload=/usr/bin/docker-compose -f $COMPOSE_FILE restart
TimeoutStartSec=300
User=$(whoami)
Group=$(whoami)

[Install]
WantedBy=multi-user.target
EOF

    sudo mv "/tmp/${PROJECT_NAME}.service" "/etc/systemd/system/"
    sudo systemctl daemon-reload
    sudo systemctl enable "${PROJECT_NAME}.service"
    
    log "Systemd service setup completed ✅"
}

# =============================================================================
# MAIN DEPLOYMENT FUNCTION
# =============================================================================

main() {
    log "🚀 Starting HODOS Marketing Platform Production Deployment"
    log "============================================================"
    
    # Execute deployment steps
    check_prerequisites
    setup_environment
    generate_secrets
    setup_ssl
    create_configs
    create_backup_scripts
    create_nginx_server_config
    build_images
    run_migrations
    deploy_services
    run_health_checks
    setup_monitoring
    setup_systemd_service
    
    # Final status report
    log "============================================================"
    log "🎉 HODOS Marketing Platform deployment completed successfully!"
    log "============================================================"
    log ""
    log "📊 Service Status:"
    docker-compose -f "$COMPOSE_FILE" ps
    log ""
    log "🔗 Access URLs:"
    log "  • Frontend: https://your-domain.com"
    log "  • API: https://your-domain.com/api"
    log "  • AI Agents: https://your-domain.com/ai"
    log "  • Flower (Celery): https://your-domain.com/flower"
    log "  • Grafana: https://your-domain.com/grafana"
    log ""
    log "📝 Important Files:"
    log "  • Environment: $ENV_FILE"
    log "  • Docker Compose: $COMPOSE_FILE"
    log "  • Logs: $LOGS_DIR"
    log "  • Backups: $BACKUP_DIR"
    log ""
    log "🛡️ Security Reminders:"
    log "  1. Change default passwords in $ENV_FILE"
    log "  2. Configure firewall rules"
    log "  3. Set up SSL certificates (if not using Let's Encrypt)"
    log "  4. Configure monitoring alerts"
    log "  5. Test backup procedures"
    log "  6. Set up log rotation"
    log ""
    log "⚙️  Management Commands:"
    log "  • Start: sudo systemctl start $PROJECT_NAME"
    log "  • Stop: sudo systemctl stop $PROJECT_NAME"
    log "  • Restart: sudo systemctl restart $PROJECT_NAME"
    log "  • Status: docker-compose -f $COMPOSE_FILE ps"
    log "  • Logs: docker-compose -f $COMPOSE_FILE logs -f [service]"
    log "  • Backup: ./scripts/system-backup.sh"
    log ""
    log "🚀 Your HODOS Marketing Platform is now running in production!"
}

# =============================================================================
# SCRIPT EXECUTION
# =============================================================================

# Trap errors and cleanup
trap 'error "Deployment failed at line $LINENO"' ERR

# Run main function
main "$@"