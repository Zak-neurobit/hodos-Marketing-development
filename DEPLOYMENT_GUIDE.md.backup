# HODOS Marketing Platform - Deployment Guide

## Table of Contents
1. [System Requirements](#system-requirements)
2. [Environment Setup](#environment-setup)
3. [Database Setup](#database-setup)
4. [Backend Deployment](#backend-deployment)
5. [Frontend Deployment](#frontend-deployment)
6. [Worker Deployment](#worker-deployment)
7. [Monitoring Setup](#monitoring-setup)
8. [SSL & Domain Configuration](#ssl--domain-configuration)
9. [Backup & Recovery](#backup--recovery)
10. [Scaling Guidelines](#scaling-guidelines)

## System Requirements

### Minimum Requirements (Small Business)
- **Server**: 4 vCPUs, 8GB RAM, 100GB SSD
- **Database**: PostgreSQL 16, 2 vCPUs, 4GB RAM
- **Redis**: 2GB RAM
- **OS**: Ubuntu 22.04 LTS or similar

### Recommended Requirements (Enterprise)
- **API Servers**: 3x (8 vCPUs, 16GB RAM each)
- **Database**: PostgreSQL 16 cluster, 8 vCPUs, 32GB RAM
- **Redis**: Cluster mode, 8GB RAM
- **Load Balancer**: Nginx or AWS ALB
- **CDN**: CloudFlare or AWS CloudFront

## Environment Setup

### 1. Create Production Environment File
```bash
cp .env.example .env.production
```

### 2. Configure Environment Variables
```bash
# Application
APP_NAME="HODOS Marketing"
ENVIRONMENT=production
DEBUG=False
SECRET_KEY=<generate-secure-key>
API_URL=https://api.hodos.marketing
FRONTEND_URL=https://app.hodos.marketing

# Database
DATABASE_URL=postgresql://user:password@localhost:5432/hodos_prod

# Redis
REDIS_URL=redis://localhost:6379
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/1

# Platform APIs
FACEBOOK_APP_ID=
FACEBOOK_APP_SECRET=
GOOGLE_ADS_DEVELOPER_TOKEN=
GOOGLE_ADS_CLIENT_ID=
GOOGLE_ADS_CLIENT_SECRET=
TIKTOK_APP_ID=
TIKTOK_APP_SECRET=
LINKEDIN_CLIENT_ID=
LINKEDIN_CLIENT_SECRET=

# AWS
AWS_ACCESS_KEY_ID=
AWS_SECRET_ACCESS_KEY=
AWS_REGION=us-east-1
S3_BUCKET_NAME=hodos-marketing-prod

# Email
SENDGRID_API_KEY=
DEFAULT_FROM_EMAIL=noreply@hodos.marketing
DEFAULT_FROM_NAME="HODOS Marketing"
SUPPORT_EMAIL=support@hodos.marketing

# Payments
STRIPE_SECRET_KEY=
STRIPE_PUBLISHABLE_KEY=
STRIPE_WEBHOOK_SECRET=

# GoHighLevel CRM
GHL_API_KEY=
GHL_LOCATION_ID=
GHL_WEBHOOK_SECRET=

# Monitoring
SENTRY_DSN=

# AI Services
OPENAI_API_KEY=
```

## Database Setup

### 1. Install PostgreSQL
```bash
sudo apt update
sudo apt install postgresql-16 postgresql-contrib-16
```

### 2. Create Database and User
```sql
CREATE USER hodos_user WITH PASSWORD 'secure_password';
CREATE DATABASE hodos_prod OWNER hodos_user;
GRANT ALL PRIVILEGES ON DATABASE hodos_prod TO hodos_user;
```

### 3. Run Migrations
```bash
cd backend
alembic upgrade head
```

### 4. Enable Database Extensions
```sql
\c hodos_prod
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";
```

## Backend Deployment

### 1. Using Docker

#### Create Dockerfile
```dockerfile
FROM python:3.12-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Run with Gunicorn
CMD ["gunicorn", "main:app", "-w", "4", "-k", "uvicorn.workers.UvicornWorker", "-b", "0.0.0.0:8000"]
```

#### Build and Run
```bash
docker build -t hodos-backend .
docker run -d --name hodos-api \
  --env-file .env.production \
  -p 8000:8000 \
  hodos-backend
```

### 2. Using Systemd

#### Create Service File
```ini
# /etc/systemd/system/hodos-api.service
[Unit]
Description=HODOS Marketing API
After=network.target

[Service]
Type=notify
User=hodos
WorkingDirectory=/opt/hodos/backend
Environment="PATH=/opt/hodos/venv/bin"
ExecStart=/opt/hodos/venv/bin/gunicorn main:app \
    -w 4 \
    -k uvicorn.workers.UvicornWorker \
    -b 0.0.0.0:8000 \
    --access-logfile - \
    --error-logfile -
Restart=always

[Install]
WantedBy=multi-user.target
```

#### Start Service
```bash
sudo systemctl enable hodos-api
sudo systemctl start hodos-api
```

## Frontend Deployment

### 1. Build Frontend
```bash
cd frontend
npm install
npm run build
```

### 2. Deploy with Nginx
```nginx
# /etc/nginx/sites-available/hodos-frontend
server {
    listen 80;
    server_name app.hodos.marketing;
    
    location / {
        proxy_pass http://localhost:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }
}
```

### 3. Deploy with Vercel (Recommended)
```bash
npm i -g vercel
vercel --prod
```

## Worker Deployment

### 1. Celery Worker Service
```ini
# /etc/systemd/system/hodos-worker.service
[Unit]
Description=HODOS Celery Worker
After=network.target

[Service]
Type=forking
User=hodos
WorkingDirectory=/opt/hodos/backend
Environment="PATH=/opt/hodos/venv/bin"
ExecStart=/opt/hodos/venv/bin/celery -A core.celery_app worker \
    --loglevel=info \
    --concurrency=4 \
    --max-tasks-per-child=1000
Restart=always

[Install]
WantedBy=multi-user.target
```

### 2. Celery Beat Service
```ini
# /etc/systemd/system/hodos-beat.service
[Unit]
Description=HODOS Celery Beat
After=network.target

[Service]
Type=simple
User=hodos
WorkingDirectory=/opt/hodos/backend
Environment="PATH=/opt/hodos/venv/bin"
ExecStart=/opt/hodos/venv/bin/celery -A core.celery_app beat \
    --loglevel=info \
    --schedule=/var/run/celery/celerybeat-schedule
Restart=always

[Install]
WantedBy=multi-user.target
```

## Monitoring Setup

### 1. Prometheus Configuration
```yaml
# prometheus.yml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'hodos-api'
    static_configs:
      - targets: ['localhost:8000']
    metrics_path: '/api/v1/monitoring/metrics'
    bearer_token: 'your-admin-token'
```

### 2. Grafana Dashboard
Import the dashboard from `monitoring/grafana-dashboard.json`

### 3. Sentry Setup
```python
# Already configured in core/monitoring.py
# Just set SENTRY_DSN in environment
```

## SSL & Domain Configuration

### 1. Install Certbot
```bash
sudo apt install certbot python3-certbot-nginx
```

### 2. Generate SSL Certificate
```bash
sudo certbot --nginx -d api.hodos.marketing -d app.hodos.marketing
```

### 3. Auto-renewal
```bash
sudo systemctl enable certbot.timer
```

## Backup & Recovery

### 1. Database Backup Script
```bash
#!/bin/bash
# /opt/hodos/scripts/backup.sh

DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/backups/postgres"
DB_NAME="hodos_prod"

# Create backup
pg_dump $DB_NAME | gzip > $BACKUP_DIR/backup_$DATE.sql.gz

# Upload to S3
aws s3 cp $BACKUP_DIR/backup_$DATE.sql.gz s3://hodos-backups/postgres/

# Keep only last 7 days locally
find $BACKUP_DIR -name "backup_*.sql.gz" -mtime +7 -delete
```

### 2. Cron Job
```bash
# Add to crontab
0 2 * * * /opt/hodos/scripts/backup.sh
```

## Scaling Guidelines

### Horizontal Scaling

#### 1. API Servers
- Use load balancer (Nginx, HAProxy, or AWS ALB)
- Minimum 3 instances for HA
- Session affinity for WebSocket connections

#### 2. Database
- Use PostgreSQL streaming replication
- Read replicas for analytics queries
- Connection pooling with PgBouncer

#### 3. Redis
- Use Redis Cluster for > 100GB data
- Separate instances for cache and queues

### Vertical Scaling

#### When to Scale Up
- CPU usage > 70% sustained
- Memory usage > 85%
- Database connections > 80% of max
- Response time > 500ms p95

### Caching Strategy
- Redis for session storage
- CloudFlare for static assets
- Database query caching
- API response caching

## Production Checklist

- [ ] Environment variables configured
- [ ] Database migrated and optimized
- [ ] SSL certificates installed
- [ ] Monitoring configured
- [ ] Backup strategy implemented
- [ ] Rate limiting enabled
- [ ] Security headers configured
- [ ] Error tracking (Sentry) active
- [ ] Log rotation configured
- [ ] Health checks passing
- [ ] Load testing completed
- [ ] Disaster recovery plan documented

## Support

For deployment assistance:
- Email: devops@hodos.marketing
- Slack: #hodos-deployment
- Documentation: https://docs.hodos.marketing/deployment

---

© 2024-2025 HODOS Marketing. All Rights Reserved.