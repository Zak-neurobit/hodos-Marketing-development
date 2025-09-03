# HODOS Marketing Platform Deployment Guide

**Purpose:** Complete deployment guide from development to production  
**Audience:** DevOps engineers, system administrators, developers  
**Scope:** Docker, Kubernetes, cloud platforms, SSL, monitoring  
**Last Updated:** 2025-01-10

## Quick Start

Get HODOS Marketing running in under 5 minutes:

```bash
# Clone repository
git clone https://github.com/hodos/marketing-platform.git
cd hodos-marketing

# Quick production deployment
chmod +x deploy.sh
./deploy.sh production

# Access your platform
# Frontend: https://localhost:3002
# API: https://localhost:8001
# AI Dashboard: https://localhost:7860
```

For detailed setup, continue reading below.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Environment Configuration](#environment-configuration)
3. [Docker Deployment](#docker-deployment)
4. [Kubernetes Deployment](#kubernetes-deployment)
5. [Cloud Platform Deployment](#cloud-platform-deployment)
6. [SSL Certificate Setup](#ssl-certificate-setup)
7. [Monitoring Setup](#monitoring-setup)
8. [Backup Strategy](#backup-strategy)
9. [Production Checklist](#production-checklist)
10. [Troubleshooting](#troubleshooting)

## Prerequisites

### System Requirements

**Minimum Requirements:**
- CPU: 4 cores
- RAM: 8GB
- Storage: 50GB SSD
- Network: 100 Mbps

**Recommended for Production:**
- CPU: 8+ cores
- RAM: 32GB+
- Storage: 200GB+ NVMe SSD
- Network: 1 Gbps
- Load Balancer

### Software Dependencies

```bash
# Required Software
- Docker 24.0+
- Docker Compose 2.20+
- Python 3.12+
- Node.js 20+
- PostgreSQL 16+
- Redis 7+

# Optional (for Kubernetes)
- Kubernetes 1.28+
- Helm 3.12+
- kubectl
```

### Installation Commands

```bash
# Ubuntu/Debian
sudo apt update
sudo apt install -y docker.io docker-compose-plugin python3.12 nodejs npm postgresql-16 redis-server

# macOS
brew install docker docker-compose python@3.12 node postgresql redis

# Enable Docker service
sudo systemctl enable docker
sudo systemctl start docker
```

## Environment Configuration

### Core Environment Variables

Create `.env.production` file:

```bash
# ================================
# CORE APPLICATION SETTINGS
# ================================
PROJECT_NAME="HODOS Marketing"
ENVIRONMENT="production"
DEBUG=false
SECRET_KEY="your-super-secure-secret-key-here"
ALLOWED_HOSTS="yourdomain.com,www.yourdomain.com"

# ================================
# DATABASE CONFIGURATION
# ================================
DATABASE_URL="postgresql://hodos_user:secure_password@localhost:5432/hodos_prod"
DATABASE_POOL_SIZE=20
DATABASE_MAX_OVERFLOW=30
DATABASE_POOL_TIMEOUT=30

# ================================
# REDIS CONFIGURATION
# ================================
REDIS_URL="redis://:redis_password@localhost:6379/0"
REDIS_MAX_CONNECTIONS=50
REDIS_SOCKET_TIMEOUT=5

# ================================
# AI SERVICES
# ================================
OPENAI_API_KEY="sk-your-openai-api-key"
OPENAI_MODEL="gpt-4-turbo-preview"
OPENAI_MAX_TOKENS=4000
OPENAI_TEMPERATURE=0.7

# ================================
# ADVERTISING PLATFORM APIs
# ================================

# Facebook/Meta
FACEBOOK_APP_ID="your-facebook-app-id"
FACEBOOK_APP_SECRET="your-facebook-app-secret"
FACEBOOK_VERIFY_TOKEN="your-webhook-verify-token"

# Google Ads
GOOGLE_ADS_CUSTOMER_ID="123-456-7890"
GOOGLE_ADS_DEVELOPER_TOKEN="your-google-ads-developer-token"
GOOGLE_CLIENT_ID="your-google-client-id"
GOOGLE_CLIENT_SECRET="your-google-client-secret"

# TikTok
TIKTOK_APP_ID="your-tiktok-app-id"
TIKTOK_APP_SECRET="your-tiktok-app-secret"
TIKTOK_SANDBOX_MODE=false

# LinkedIn
LINKEDIN_CLIENT_ID="your-linkedin-client-id"
LINKEDIN_CLIENT_SECRET="your-linkedin-client-secret"

# YouTube
YOUTUBE_API_KEY="your-youtube-api-key"

# ================================
# BUSINESS INTEGRATIONS
# ================================

# GoHighLevel
GHL_API_KEY="your-ghl-api-key"
GHL_LOCATION_ID="your-ghl-location-id"

# Stripe
STRIPE_PUBLISHABLE_KEY="pk_live_your-stripe-publishable-key"
STRIPE_SECRET_KEY="sk_live_your-stripe-secret-key"
STRIPE_WEBHOOK_SECRET="whsec_your-webhook-secret"

# ================================
# STORAGE & SERVICES
# ================================

# AWS S3
AWS_ACCESS_KEY_ID="your-aws-access-key"
AWS_SECRET_ACCESS_KEY="your-aws-secret-key"
AWS_S3_BUCKET_NAME="hodos-production-assets"
AWS_S3_REGION="us-east-1"

# Email Services
SENDGRID_API_KEY="SG.your-sendgrid-api-key"
FROM_EMAIL="noreply@yourdomain.com"

# ================================
# SECURITY SETTINGS
# ================================
JWT_SECRET_KEY="your-jwt-secret-key"
JWT_ALGORITHM="HS256"
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=60
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7

CORS_ORIGINS="https://yourdomain.com,https://www.yourdomain.com"
CORS_ALLOW_CREDENTIALS=true

# Rate Limiting
RATE_LIMIT_PER_MINUTE=1000
RATE_LIMIT_BURST=100

# ================================
# MONITORING & LOGGING
# ================================
SENTRY_DSN="your-sentry-dsn"
LOG_LEVEL="INFO"
PROMETHEUS_ENABLED=true
METRICS_PORT=9090

# ================================
# FEATURE FLAGS
# ================================
ENABLE_AI_AGENTS=true
ENABLE_REAL_TIME_UPDATES=true
ENABLE_ADVANCED_ANALYTICS=true
ENABLE_WHITE_LABEL=false
```

### Generate Secure Keys

```bash
# Generate secure secret keys
python -c "import secrets; print('SECRET_KEY=' + secrets.token_urlsafe(50))"
python -c "import secrets; print('JWT_SECRET_KEY=' + secrets.token_urlsafe(50))"

# Or use the provided script
python backend/scripts/generate_secrets.py > .env.secrets
```

### Environment Validation

```bash
# Validate all environment variables
python backend/scripts/validate_env.py

# Check platform API connectivity
python backend/scripts/test_integrations.py
```

## Docker Deployment

### Production Docker Compose

**docker-compose.production.yml:**

```yaml
version: '3.8'

services:
  # Frontend Service
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
      target: production
    ports:
      - "3002:3000"
    environment:
      - NODE_ENV=production
      - NEXT_PUBLIC_API_URL=https://api.yourdomain.com
    volumes:
      - frontend_assets:/app/.next/static
    restart: unless-stopped
    depends_on:
      - backend
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:3000/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  # Backend API Service
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
      target: production
    ports:
      - "8001:8001"
    env_file:
      - .env.production
    volumes:
      - backend_logs:/app/logs
      - backend_uploads:/app/uploads
    restart: unless-stopped
    depends_on:
      - postgres
      - redis
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8001/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  # AI Agents Dashboard
  ai-dashboard:
    build:
      context: ./backend
      dockerfile: Dockerfile.agents
    ports:
      - "7860:7860"
    env_file:
      - .env.production
    volumes:
      - agent_logs:/app/logs
    restart: unless-stopped
    depends_on:
      - backend
      - redis

  # PostgreSQL Database
  postgres:
    image: postgres:16-alpine
    environment:
      - POSTGRES_DB=hodos_production
      - POSTGRES_USER=hodos_user
      - POSTGRES_PASSWORD=secure_database_password
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./backend/scripts/init-db.sql:/docker-entrypoint-initdb.d/init.sql
    ports:
      - "5432:5432"
    restart: unless-stopped
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U hodos_user -d hodos_production"]
      interval: 10s
      timeout: 5s
      retries: 5

  # Redis Cache
  redis:
    image: redis:7-alpine
    command: redis-server --requirepass redis_secure_password --appendonly yes
    volumes:
      - redis_data:/data
    ports:
      - "6379:6379"
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "redis-cli", "--raw", "incr", "ping"]
      interval: 10s
      timeout: 5s
      retries: 3

  # Celery Worker
  celery-worker:
    build:
      context: ./backend
      dockerfile: Dockerfile
      target: production
    command: celery -A core.celery_app worker --loglevel=info --concurrency=4
    env_file:
      - .env.production
    volumes:
      - celery_logs:/app/logs
    restart: unless-stopped
    depends_on:
      - postgres
      - redis

  # Celery Beat Scheduler
  celery-beat:
    build:
      context: ./backend
      dockerfile: Dockerfile
      target: production
    command: celery -A core.celery_app beat --loglevel=info
    env_file:
      - .env.production
    volumes:
      - celery_logs:/app/logs
      - celery_schedule:/app/celerybeat-schedule
    restart: unless-stopped
    depends_on:
      - postgres
      - redis

  # Nginx Reverse Proxy
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.production.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/ssl:/etc/nginx/ssl:ro
      - frontend_assets:/var/www/static
    restart: unless-stopped
    depends_on:
      - frontend
      - backend

  # Flower (Celery Monitoring)
  flower:
    build:
      context: ./backend
      dockerfile: Dockerfile
      target: production
    command: celery -A core.celery_app flower --port=5555
    ports:
      - "5555:5555"
    env_file:
      - .env.production
    restart: unless-stopped
    depends_on:
      - redis

volumes:
  postgres_data:
    driver: local
  redis_data:
    driver: local
  frontend_assets:
    driver: local
  backend_logs:
    driver: local
  backend_uploads:
    driver: local
  agent_logs:
    driver: local
  celery_logs:
    driver: local
  celery_schedule:
    driver: local

networks:
  default:
    name: hodos-network
    driver: bridge
```

### Deployment Commands

```bash
# 1. Prepare environment
cp docker-compose.production.yml docker-compose.yml
cp .env.example .env.production
# Edit .env.production with your values

# 2. Build images
docker-compose build --no-cache

# 3. Run database migrations
docker-compose run --rm backend alembic upgrade head

# 4. Create superuser
docker-compose run --rm backend python scripts/create_superuser.py

# 5. Start all services
docker-compose up -d

# 6. Verify deployment
docker-compose ps
docker-compose logs -f
```

### Service Management

```bash
# View running containers
docker-compose ps

# View logs
docker-compose logs -f [service-name]

# Restart services
docker-compose restart [service-name]

# Scale services
docker-compose up -d --scale celery-worker=3

# Update and redeploy
git pull
docker-compose build
docker-compose up -d

# Stop all services
docker-compose down
```

## Kubernetes Deployment

### Prerequisites

```bash
# Install kubectl
curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
sudo install -o root -g root -m 0755 kubectl /usr/local/bin/kubectl

# Install Helm
curl https://baltocdn.com/helm/signing.asc | gpg --dearmor | sudo tee /usr/share/keyrings/helm.gpg > /dev/null
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/helm.gpg] https://baltocdn.com/helm/stable/debian/ all main" | sudo tee /etc/apt/sources.list.d/helm-stable-debian.list
sudo apt-get update
sudo apt-get install helm
```

### Namespace and Secrets

```bash
# Create namespace
kubectl create namespace hodos-production

# Create ConfigMap from environment file
kubectl create configmap hodos-config --from-env-file=.env.production -n hodos-production

# Create secrets
kubectl create secret generic hodos-secrets \
  --from-literal=DATABASE_PASSWORD="your-db-password" \
  --from-literal=JWT_SECRET_KEY="your-jwt-secret" \
  --from-literal=OPENAI_API_KEY="your-openai-key" \
  --from-literal=STRIPE_SECRET_KEY="your-stripe-key" \
  -n hodos-production

# Create TLS secret for SSL
kubectl create secret tls hodos-tls \
  --cert=ssl/cert.pem \
  --key=ssl/key.pem \
  -n hodos-production
```

### PostgreSQL Deployment

**k8s/postgres-deployment.yaml:**

```yaml
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: postgres
  namespace: hodos-production
spec:
  serviceName: postgres
  replicas: 1
  selector:
    matchLabels:
      app: postgres
  template:
    metadata:
      labels:
        app: postgres
    spec:
      containers:
      - name: postgres
        image: postgres:16-alpine
        env:
        - name: POSTGRES_DB
          value: "hodos_production"
        - name: POSTGRES_USER
          value: "hodos_user"
        - name: POSTGRES_PASSWORD
          valueFrom:
            secretKeyRef:
              name: hodos-secrets
              key: DATABASE_PASSWORD
        ports:
        - containerPort: 5432
        volumeMounts:
        - name: postgres-storage
          mountPath: /var/lib/postgresql/data
        resources:
          requests:
            memory: "1Gi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "1000m"
  volumeClaimTemplates:
  - metadata:
      name: postgres-storage
    spec:
      accessModes: ["ReadWriteOnce"]
      resources:
        requests:
          storage: 20Gi
---
apiVersion: v1
kind: Service
metadata:
  name: postgres
  namespace: hodos-production
spec:
  selector:
    app: postgres
  ports:
  - port: 5432
    targetPort: 5432
  clusterIP: None
```

### Backend Deployment

**k8s/backend-deployment.yaml:**

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: backend
  namespace: hodos-production
spec:
  replicas: 3
  selector:
    matchLabels:
      app: backend
  template:
    metadata:
      labels:
        app: backend
    spec:
      containers:
      - name: backend
        image: hodos/backend:latest
        ports:
        - containerPort: 8001
        envFrom:
        - configMapRef:
            name: hodos-config
        - secretRef:
            name: hodos-secrets
        resources:
          requests:
            memory: "1Gi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "1000m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8001
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8001
          initialDelaySeconds: 5
          periodSeconds: 5
---
apiVersion: v1
kind: Service
metadata:
  name: backend
  namespace: hodos-production
spec:
  selector:
    app: backend
  ports:
  - port: 8001
    targetPort: 8001
  type: ClusterIP
```

### Horizontal Pod Autoscaler

**k8s/hpa.yaml:**

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: backend-hpa
  namespace: hodos-production
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: backend
  minReplicas: 3
  maxReplicas: 20
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
```

### Ingress Configuration

**k8s/ingress.yaml:**

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: hodos-ingress
  namespace: hodos-production
  annotations:
    kubernetes.io/ingress.class: "nginx"
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
    nginx.ingress.kubernetes.io/proxy-body-size: "100m"
    nginx.ingress.kubernetes.io/rate-limit: "1000"
spec:
  tls:
  - hosts:
    - yourdomain.com
    - api.yourdomain.com
    - app.yourdomain.com
    secretName: hodos-tls
  rules:
  - host: app.yourdomain.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: frontend
            port:
              number: 3000
  - host: api.yourdomain.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: backend
            port:
              number: 8001
```

### Deploy to Kubernetes

```bash
# Apply all configurations
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/postgres-deployment.yaml
kubectl apply -f k8s/redis-deployment.yaml
kubectl apply -f k8s/backend-deployment.yaml
kubectl apply -f k8s/frontend-deployment.yaml
kubectl apply -f k8s/ingress.yaml
kubectl apply -f k8s/hpa.yaml

# Check deployment status
kubectl get pods -n hodos-production
kubectl get services -n hodos-production
kubectl get ingress -n hodos-production

# View logs
kubectl logs -f deployment/backend -n hodos-production
```

## Cloud Platform Deployment

### AWS ECS with Fargate

**Infrastructure as Code (Terraform):**

```hcl
# infrastructure/aws/main.tf
provider "aws" {
  region = "us-east-1"
}

# VPC Configuration
resource "aws_vpc" "hodos_vpc" {
  cidr_block           = "10.0.0.0/16"
  enable_dns_hostnames = true
  enable_dns_support   = true
  
  tags = {
    Name = "hodos-production-vpc"
  }
}

# ECS Cluster
resource "aws_ecs_cluster" "hodos_cluster" {
  name = "hodos-production"
  
  setting {
    name  = "containerInsights"
    value = "enabled"
  }
}

# RDS PostgreSQL
resource "aws_db_instance" "hodos_db" {
  identifier = "hodos-production"
  
  engine         = "postgres"
  engine_version = "16.1"
  instance_class = "db.t3.medium"
  
  allocated_storage     = 100
  max_allocated_storage = 1000
  storage_encrypted     = true
  
  db_name  = "hodos_production"
  username = "hodos_user"
  password = var.database_password
  
  vpc_security_group_ids = [aws_security_group.rds.id]
  db_subnet_group_name   = aws_db_subnet_group.hodos.name
  
  backup_retention_period = 7
  backup_window          = "03:00-04:00"
  maintenance_window     = "sun:04:00-sun:05:00"
  
  skip_final_snapshot = false
  deletion_protection = true
  
  tags = {
    Name = "hodos-production-db"
  }
}

# ElastiCache Redis
resource "aws_elasticache_subnet_group" "hodos" {
  name       = "hodos-cache-subnet"
  subnet_ids = aws_subnet.private[*].id
}

resource "aws_elasticache_replication_group" "hodos_redis" {
  replication_group_id       = "hodos-production"
  description                = "Redis cluster for HODOS Marketing"
  
  node_type          = "cache.t3.medium"
  port               = 6379
  parameter_group    = "default.redis7"
  
  num_cache_clusters = 2
  
  subnet_group_name  = aws_elasticache_subnet_group.hodos.name
  security_group_ids = [aws_security_group.redis.id]
  
  at_rest_encryption_enabled = true
  transit_encryption_enabled = true
  auth_token                 = var.redis_password
  
  tags = {
    Name = "hodos-production-redis"
  }
}

# Application Load Balancer
resource "aws_lb" "hodos_alb" {
  name               = "hodos-production-alb"
  internal           = false
  load_balancer_type = "application"
  security_groups    = [aws_security_group.alb.id]
  subnets           = aws_subnet.public[*].id
  
  enable_deletion_protection = true
  
  tags = {
    Name = "hodos-production-alb"
  }
}
```

### Google Cloud Platform

**Cloud Run Deployment:**

```bash
# Build and push to Google Container Registry
gcloud builds submit --config cloudbuild.yaml

# Deploy backend service
gcloud run deploy hodos-backend \
  --image gcr.io/your-project/hodos-backend \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars="$(cat .env.production | tr '\n' ',')" \
  --memory 2Gi \
  --cpu 2 \
  --max-instances 100

# Deploy frontend service
gcloud run deploy hodos-frontend \
  --image gcr.io/your-project/hodos-frontend \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --memory 1Gi \
  --cpu 1 \
  --max-instances 50
```

**cloudbuild.yaml:**

```yaml
steps:
  # Build backend
  - name: 'gcr.io/cloud-builders/docker'
    args: ['build', '-t', 'gcr.io/$PROJECT_ID/hodos-backend', './backend']
  
  # Build frontend
  - name: 'gcr.io/cloud-builders/docker'
    args: ['build', '-t', 'gcr.io/$PROJECT_ID/hodos-frontend', './frontend']
  
  # Push images
  - name: 'gcr.io/cloud-builders/docker'
    args: ['push', 'gcr.io/$PROJECT_ID/hodos-backend']
  
  - name: 'gcr.io/cloud-builders/docker'
    args: ['push', 'gcr.io/$PROJECT_ID/hodos-frontend']

images:
  - 'gcr.io/$PROJECT_ID/hodos-backend'
  - 'gcr.io/$PROJECT_ID/hodos-frontend'
```

### Azure Container Instances

```bash
# Create resource group
az group create --name hodos-production --location eastus

# Create PostgreSQL server
az postgres flexible-server create \
  --resource-group hodos-production \
  --name hodos-db \
  --admin-user hodos_admin \
  --admin-password your-secure-password \
  --sku-name Standard_B2s \
  --storage-size 128 \
  --version 16

# Deploy using ARM template
az deployment group create \
  --resource-group hodos-production \
  --template-file azure/template.json \
  --parameters @azure/parameters.production.json
```

## SSL Certificate Setup

### Let's Encrypt (Production)

```bash
# Install Certbot
sudo apt-get update
sudo apt-get install -y certbot python3-certbot-nginx

# Generate certificates
sudo certbot certonly --standalone \
  -d yourdomain.com \
  -d www.yourdomain.com \
  -d api.yourdomain.com \
  -d app.yourdomain.com \
  --email admin@yourdomain.com \
  --agree-tos \
  --no-eff-email

# Set up auto-renewal
sudo crontab -e
# Add: 0 12 * * * /usr/bin/certbot renew --quiet
```

### SSL Configuration for Nginx

**nginx/ssl-production.conf:**

```nginx
# SSL Configuration
ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;

# SSL Settings
ssl_protocols TLSv1.2 TLSv1.3;
ssl_ciphers ECDHE-RSA-AES128-GCM-SHA256:ECDHE-RSA-AES256-GCM-SHA384;
ssl_prefer_server_ciphers off;

# Security Headers
add_header Strict-Transport-Security "max-age=63072000" always;
add_header X-Frame-Options DENY;
add_header X-Content-Type-Options nosniff;
add_header X-XSS-Protection "1; mode=block";
add_header Referrer-Policy "strict-origin-when-cross-origin";

# OCSP Stapling
ssl_stapling on;
ssl_stapling_verify on;
ssl_trusted_certificate /etc/letsencrypt/live/yourdomain.com/chain.pem;
```

### Automated SSL Renewal

```bash
#!/bin/bash
# scripts/renew-ssl.sh

# Renew certificates
certbot renew --quiet

# Reload nginx if renewal was successful
if [ $? -eq 0 ]; then
    docker-compose exec nginx nginx -s reload
    echo "SSL certificates renewed and nginx reloaded"
else
    echo "SSL renewal failed"
    exit 1
fi
```

## Monitoring Setup

### Prometheus and Grafana

**docker-compose.monitoring.yml:**

```yaml
version: '3.8'

services:
  prometheus:
    image: prom/prometheus:latest
    container_name: prometheus
    ports:
      - "9090:9090"
    volumes:
      - ./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
      - '--web.console.libraries=/etc/prometheus/console_libraries'
      - '--web.console.templates=/etc/prometheus/consoles'
      - '--web.enable-lifecycle'
    restart: unless-stopped

  grafana:
    image: grafana/grafana:latest
    container_name: grafana
    ports:
      - "3001:3000"
    volumes:
      - grafana_data:/var/lib/grafana
      - ./monitoring/grafana/dashboards:/etc/grafana/provisioning/dashboards
      - ./monitoring/grafana/datasources:/etc/grafana/provisioning/datasources
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin123
      - GF_USERS_ALLOW_SIGN_UP=false
    restart: unless-stopped

  alertmanager:
    image: prom/alertmanager:latest
    container_name: alertmanager
    ports:
      - "9093:9093"
    volumes:
      - ./monitoring/alertmanager.yml:/etc/alertmanager/alertmanager.yml
      - alertmanager_data:/alertmanager
    restart: unless-stopped

volumes:
  prometheus_data:
  grafana_data:
  alertmanager_data:
```

### Prometheus Configuration

**monitoring/prometheus.yml:**

```yaml
global:
  scrape_interval: 15s
  evaluation_interval: 15s

rule_files:
  - "alert_rules.yml"

alerting:
  alertmanagers:
    - static_configs:
        - targets:
          - alertmanager:9093

scrape_configs:
  - job_name: 'hodos-backend'
    static_configs:
      - targets: ['backend:8001']
    metrics_path: '/metrics'
    scrape_interval: 10s

  - job_name: 'postgres'
    static_configs:
      - targets: ['postgres:5432']

  - job_name: 'redis'
    static_configs:
      - targets: ['redis:6379']

  - job_name: 'nginx'
    static_configs:
      - targets: ['nginx:80']
```

### Alert Rules

**monitoring/alert_rules.yml:**

```yaml
groups:
- name: hodos_alerts
  rules:
  - alert: HighErrorRate
    expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.1
    for: 5m
    labels:
      severity: critical
    annotations:
      summary: High error rate detected
      description: "Error rate is {{ $value }} for {{ $labels.instance }}"

  - alert: HighMemoryUsage
    expr: (container_memory_usage_bytes / container_spec_memory_limit_bytes) * 100 > 85
    for: 5m
    labels:
      severity: warning
    annotations:
      summary: High memory usage
      description: "Memory usage is {{ $value }}% for {{ $labels.container }}"

  - alert: DatabaseConnectionFailure
    expr: up{job="postgres"} == 0
    for: 1m
    labels:
      severity: critical
    annotations:
      summary: Database connection failure
      description: "PostgreSQL database is down"
```

## Backup Strategy

### Database Backups

```bash
#!/bin/bash
# scripts/backup-database.sh

BACKUP_DIR="/backups/postgres"
DATE=$(date +%Y%m%d_%H%M%S)
DAYS_TO_KEEP=30

# Create backup directory
mkdir -p $BACKUP_DIR

# Perform backup
docker exec hodos-postgres pg_dump -U hodos_user hodos_production | \
  gzip > $BACKUP_DIR/hodos_backup_$DATE.sql.gz

# Upload to S3
aws s3 cp $BACKUP_DIR/hodos_backup_$DATE.sql.gz \
  s3://hodos-backups/database/

# Clean old backups
find $BACKUP_DIR -name "*.sql.gz" -mtime +$DAYS_TO_KEEP -delete

echo "Backup completed: hodos_backup_$DATE.sql.gz"
```

### Redis Backups

```bash
#!/bin/bash
# scripts/backup-redis.sh

BACKUP_DIR="/backups/redis"
DATE=$(date +%Y%m%d_%H%M%S)

mkdir -p $BACKUP_DIR

# Trigger Redis save
docker exec hodos-redis redis-cli BGSAVE

# Wait for save to complete
sleep 10

# Copy dump file
docker cp hodos-redis:/data/dump.rdb $BACKUP_DIR/redis_$DATE.rdb

# Upload to S3
aws s3 cp $BACKUP_DIR/redis_$DATE.rdb s3://hodos-backups/redis/

echo "Redis backup completed: redis_$DATE.rdb"
```

### Automated Backup Scheduling

```bash
# Add to crontab (crontab -e)
# Database backup every day at 2 AM
0 2 * * * /path/to/hodos/scripts/backup-database.sh

# Redis backup every 6 hours
0 */6 * * * /path/to/hodos/scripts/backup-redis.sh

# Full system backup weekly
0 1 * * 0 /path/to/hodos/scripts/full-backup.sh
```

## Production Checklist

### Pre-Deployment Checklist

**Environment Setup:**
- [ ] All environment variables configured and validated
- [ ] Database credentials secured
- [ ] API keys for all platforms obtained
- [ ] SSL certificates installed and valid
- [ ] Domain DNS properly configured
- [ ] Firewall rules configured (ports 80, 443 open)

**Security Checklist:**
- [ ] Changed all default passwords
- [ ] Rate limiting enabled and configured
- [ ] CORS origins properly set
- [ ] Security headers implemented
- [ ] Input validation enabled
- [ ] Audit logging configured
- [ ] MFA enabled for admin accounts

**Performance Checklist:**
- [ ] Database indexes optimized
- [ ] Redis memory limits configured
- [ ] CDN configured for static assets
- [ ] Gzip compression enabled
- [ ] Asset optimization completed
- [ ] Caching strategy implemented

**Monitoring Checklist:**
- [ ] Prometheus metrics enabled
- [ ] Grafana dashboards imported
- [ ] Alert rules configured
- [ ] Log aggregation setup
- [ ] Uptime monitoring enabled
- [ ] Error tracking (Sentry) configured

**Backup Checklist:**
- [ ] Database backup strategy implemented
- [ ] Redis backup configured
- [ ] File storage backup enabled
- [ ] Backup restoration tested
- [ ] Off-site backup storage configured

### Post-Deployment Validation

```bash
# Health check script
#!/bin/bash
# scripts/health-check.sh

echo "Running HODOS Marketing health checks..."

# Check API health
if curl -f -s http://localhost:8001/health > /dev/null; then
    echo "✓ Backend API is healthy"
else
    echo "✗ Backend API is not responding"
    exit 1
fi

# Check frontend
if curl -f -s http://localhost:3002 > /dev/null; then
    echo "✓ Frontend is accessible"
else
    echo "✗ Frontend is not responding"
    exit 1
fi

# Check database
if docker exec hodos-postgres pg_isready -U hodos_user > /dev/null; then
    echo "✓ Database is connected"
else
    echo "✗ Database connection failed"
    exit 1
fi

# Check Redis
if docker exec hodos-redis redis-cli ping > /dev/null; then
    echo "✓ Redis is responding"
else
    echo "✗ Redis connection failed"
    exit 1
fi

# Check SSL certificate
if openssl s_client -connect yourdomain.com:443 -servername yourdomain.com < /dev/null 2>/dev/null | \
   openssl x509 -noout -dates | grep -q "After"; then
    echo "✓ SSL certificate is valid"
else
    echo "✗ SSL certificate issue detected"
fi

echo "Health check completed successfully!"
```

## Troubleshooting

### Common Issues

**1. Service Won't Start**

```bash
# Check container logs
docker-compose logs [service-name]

# Check resource usage
docker stats

# Check disk space
df -h

# Restart specific service
docker-compose restart [service-name]
```

**2. Database Connection Issues**

```bash
# Test database connection
docker exec -it hodos-postgres psql -U hodos_user -d hodos_production

# Check network connectivity
docker network inspect hodos-network

# Reset database connection
docker-compose restart postgres backend
```

**3. SSL Certificate Issues**

```bash
# Test SSL configuration
openssl s_client -connect yourdomain.com:443 -servername yourdomain.com

# Check certificate expiry
openssl x509 -in /etc/letsencrypt/live/yourdomain.com/cert.pem -noout -dates

# Renew certificate
certbot renew --force-renewal
```

**4. Performance Issues**

```bash
# Check resource usage
docker stats

# Monitor API response times
curl -w "@curl-format.txt" -o /dev/null http://localhost:8001/health

# Check database performance
docker exec hodos-postgres pg_stat_activity

# Restart services if needed
docker-compose restart
```

### Logs and Debugging

```bash
# View all service logs
docker-compose logs -f

# Specific service logs
docker-compose logs -f backend

# Follow new logs
docker-compose logs -f --tail=100

# Search logs
docker-compose logs backend | grep "ERROR"
```

### Getting Support

For deployment issues:

1. **Check logs first**: Use the logging commands above
2. **Verify configuration**: Run validation scripts
3. **Test connectivity**: Use health check scripts
4. **Documentation**: Refer to platform-specific docs
5. **Support channels**:
   - Documentation: https://docs.hodos.marketing
   - Email: support@hodos.marketing
   - Enterprise: enterprise@hodos.marketing

---

This deployment guide ensures your HODOS Marketing platform runs reliably in production 
with proper security, monitoring, and backup strategies.