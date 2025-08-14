# HODOS Marketing Platform - Deployment Guide

<div align="center">
  <img src="assets/logos/hodos-logo-transparent.png" alt="HODOS Marketing" width="300"/>
  
  # Complete Deployment Documentation
  ### From Development to Production
  #### Last Updated: January 2025
</div>

## Table of Contents

1. [Quick Start](#quick-start)
2. [Deployment Options](#deployment-options)
3. [Environment Configuration](#environment-configuration)
4. [Docker Deployment](#docker-deployment)
5. [Kubernetes Deployment](#kubernetes-deployment)
6. [Cloud Platform Deployment](#cloud-platform-deployment)
7. [SSL Configuration](#ssl-configuration)
8. [Monitoring & Logging](#monitoring--logging)
9. [Backup & Recovery](#backup--recovery)
10. [Production Checklist](#production-checklist)
11. [Troubleshooting](#troubleshooting)

---

## 🚀 Quick Start

For a quick deployment using Docker Compose:

```bash
# 1. Clone the repository
git clone https://github.com/your-org/hodos-marketing.git
cd hodos-marketing

# 2. Configure environment
cp .env.example .env.production
# Edit .env.production with your values

# 3. Deploy using the automated script
chmod +x deploy.sh
./deploy.sh deploy
```

**Access Points:**
- Frontend: https://localhost:3002
- Backend API: https://localhost:8001
- AI Agents UI: https://localhost:7860
- Flower (Celery): https://localhost:5555

For detailed setup, continue reading below.

---

## 📦 Deployment Options

### 1. Docker Compose (Recommended for Small-Medium Deployments)
- Best for: Single server deployments, development, small teams
- Pros: Simple setup, easy management
- Cons: Limited scalability

### 2. Kubernetes (Recommended for Large Scale)
- Best for: Enterprise deployments, high availability requirements
- Pros: Auto-scaling, self-healing, zero-downtime deployments
- Cons: More complex setup

### 3. Traditional Server (Systemd)
- Best for: Legacy systems, specific compliance requirements
- Pros: Direct control, no containerization overhead
- Cons: Manual scaling, complex dependency management

### 4. Cloud Platform Managed Services
- Best for: Teams wanting minimal infrastructure management
- Pros: Managed services, auto-scaling, integrated monitoring
- Cons: Vendor lock-in, potentially higher costs

---

## 🔧 Environment Configuration

### Required Environment Variables

Create `.env.production` with these required variables:

```bash
# Core Settings
PROJECT_NAME="HODOS Marketing"
ENVIRONMENT="production"
SECRET_KEY="<generate-secure-key>"
DATABASE_URL="postgresql://user:pass@host:5432/dbname"
REDIS_URL="redis://:password@host:6379"

# API Keys (Required)
OPENAI_API_KEY="sk-..."
STRIPE_SECRET_KEY="sk_live_..."
SENDGRID_API_KEY="SG..."

# Platform Integrations
FACEBOOK_APP_ID=""
FACEBOOK_APP_SECRET=""
GOOGLE_ADS_DEVELOPER_TOKEN=""
TIKTOK_APP_ID=""
LINKEDIN_CLIENT_ID=""
GHL_API_KEY=""

# Storage
AWS_ACCESS_KEY_ID=""
AWS_SECRET_ACCESS_KEY=""
S3_BUCKET_NAME="hodos-production"

# Security
JWT_SECRET="<generate-secure-key>"
CORS_ORIGINS="https://yourdomain.com"
```

**Generate secure keys:**
```bash
python backend/scripts/generate_secrets.py
```

---

## 🐳 Docker Deployment

### Production Docker Compose

1. **Prepare the environment:**
```bash
# Copy production compose file
cp docker-compose.production.yml docker-compose.yml

# Create necessary directories
mkdir -p nginx/ssl postgres-data redis-data
```

2. **Build and deploy:**
```bash
# Build all images
docker-compose build

# Start services
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f
```

3. **Service Management:**
```bash
# Stop services
./deploy.sh stop

# Restart services
./deploy.sh restart

# Update and redeploy
git pull
./deploy.sh deploy
```

### Docker Architecture

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Nginx     │────▶│   Frontend  │     │ AI Agents   │
│  (Port 80)  │     │  (Port 3000)│     │ (Port 7860) │
└──────┬──────┘     └─────────────┘     └─────────────┘
       │
       ▼
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Backend   │────▶│  PostgreSQL │     │    Redis    │
│ (Port 8001) │     │ (Port 5432) │     │ (Port 6379) │
└──────┬──────┘     └─────────────┘     └─────────────┘
       │
       ▼
┌─────────────┐     ┌─────────────┐
│Celery Worker│     │Celery Beat  │
└─────────────┘     └─────────────┘
```

---

## ☸️ Kubernetes Deployment

### Prerequisites
- Kubernetes cluster (1.19+)
- kubectl configured
- Helm 3 installed

### 1. Create Namespace and Secrets

```bash
# Create namespace
kubectl create namespace hodos-production

# Create secrets
kubectl create secret generic hodos-secrets \
  --from-env-file=.env.production \
  -n hodos-production

# Create image pull secret (if using private registry)
kubectl create secret docker-registry regcred \
  --docker-server=<your-registry> \
  --docker-username=<username> \
  --docker-password=<password> \
  -n hodos-production
```

### 2. Deploy with Helm

```bash
# Add Helm repository
helm repo add hodos https://charts.hodos.marketing
helm repo update

# Install
helm install hodos hodos/hodos-platform \
  --namespace hodos-production \
  --values k8s/values.production.yaml
```

### 3. Configure Ingress

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: hodos-ingress
  namespace: hodos-production
  annotations:
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
spec:
  tls:
  - hosts:
    - app.yourdomain.com
    - api.yourdomain.com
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

### 4. Auto-scaling Configuration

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

---

## ☁️ Cloud Platform Deployment

### AWS Deployment

1. **ECS with Fargate:**
```bash
# Deploy using AWS CDK
cd infrastructure/aws
npm install
cdk deploy HodosProductionStack
```

2. **Required AWS Services:**
- ECS Fargate for containers
- RDS PostgreSQL (Multi-AZ)
- ElastiCache Redis
- S3 for storage
- CloudFront for CDN
- ALB for load balancing
- Route53 for DNS

### Google Cloud Platform

1. **Cloud Run Deployment:**
```bash
# Build and push images
gcloud builds submit --config cloudbuild.yaml

# Deploy services
gcloud run deploy hodos-backend \
  --image gcr.io/project/hodos-backend \
  --platform managed \
  --region us-central1 \
  --set-env-vars="$(cat .env.production | tr '\n' ',')"
```

2. **Required GCP Services:**
- Cloud Run for containers
- Cloud SQL PostgreSQL
- Memorystore Redis
- Cloud Storage
- Cloud CDN
- Cloud Load Balancing

### Azure Deployment

1. **Container Instances:**
```bash
# Create resource group
az group create --name hodos-prod --location eastus

# Deploy using ARM template
az deployment group create \
  --resource-group hodos-prod \
  --template-file azure/template.json \
  --parameters @azure/parameters.prod.json
```

---

## 🔐 SSL Configuration

### Automated SSL Setup

```bash
# For Let's Encrypt (Production)
sudo ./letsencrypt-setup.sh

# For self-signed (Development)
./setup-ssl.sh
```

### Manual SSL Configuration

1. **Let's Encrypt:**
```bash
# Install certbot
brew install certbot  # macOS
apt-get install certbot  # Ubuntu

# Generate certificate
sudo certbot certonly --standalone \
  -d yourdomain.com \
  -d www.yourdomain.com \
  -d api.yourdomain.com \
  -d app.yourdomain.com

# Copy certificates
sudo cp /etc/letsencrypt/live/yourdomain.com/fullchain.pem nginx/ssl/cert.pem
sudo cp /etc/letsencrypt/live/yourdomain.com/privkey.pem nginx/ssl/key.pem
```

2. **Configure Nginx:**
```bash
# Use SSL configuration
cp nginx/conf.d/ssl-production.conf nginx/conf.d/default.conf

# Update domain
sed -i 's/hodos.ai/yourdomain.com/g' nginx/conf.d/default.conf
```

---

## 📊 Monitoring & Logging

### Prometheus & Grafana Setup

1. **Deploy monitoring stack:**
```bash
docker-compose -f docker-compose.monitoring.yml up -d
```

2. **Access dashboards:**
- Grafana: http://localhost:3001 (admin/admin)
- Prometheus: http://localhost:9090

### Logging Configuration

1. **Centralized logging with ELK:**
```yaml
logging:
  driver: "json-file"
  options:
    max-size: "100m"
    max-file: "10"
```

2. **Application logs:**
```bash
# View all logs
docker-compose logs -f

# Specific service
docker-compose logs -f backend

# With timestamps
docker-compose logs -f --timestamps
```

---

## 💾 Backup & Recovery

### Automated Backups

1. **Database backups:**
```bash
# Manual backup
./deploy.sh backup

# Automated daily backups (add to crontab)
0 2 * * * /path/to/hodos/deploy.sh backup
```

2. **Backup script example:**
```bash
#!/bin/bash
# backup.sh

# Variables
BACKUP_DIR="/backups/hodos"
DATE=$(date +%Y%m%d_%H%M%S)

# Database backup
docker exec hodos-postgres pg_dump -U hodos hodos_production | gzip > $BACKUP_DIR/db_$DATE.sql.gz

# Redis backup
docker exec hodos-redis redis-cli BGSAVE
docker cp hodos-redis:/data/dump.rdb $BACKUP_DIR/redis_$DATE.rdb

# Upload to S3
aws s3 sync $BACKUP_DIR s3://hodos-backups/
```

### Recovery Procedures

1. **Database recovery:**
```bash
# Restore from backup
gunzip < backup.sql.gz | docker exec -i hodos-postgres psql -U hodos hodos_production
```

2. **Full system recovery:**
```bash
# Stop services
docker-compose down

# Restore data
./scripts/restore-backup.sh 20240814_020000

# Start services
docker-compose up -d
```

---

## ✅ Production Checklist

### Pre-deployment
- [ ] All environment variables configured
- [ ] SSL certificates installed
- [ ] Domain DNS configured
- [ ] Firewall rules configured (80, 443 open)
- [ ] Backup strategy implemented
- [ ] Monitoring alerts configured

### Security
- [ ] Change all default passwords
- [ ] Enable rate limiting
- [ ] Configure CORS properly
- [ ] Set up WAF rules
- [ ] Enable audit logging
- [ ] Configure fail2ban

### Performance
- [ ] Database indexes optimized
- [ ] Redis memory limits set
- [ ] CDN configured
- [ ] Static assets optimized
- [ ] Gzip compression enabled

### Testing
- [ ] Run full test suite
- [ ] Load testing completed
- [ ] Security scan passed
- [ ] SSL configuration verified
- [ ] Backup/restore tested

---

## 🔧 Troubleshooting

### Common Issues

1. **Services not starting:**
```bash
# Check logs
docker-compose logs <service-name>

# Check resources
docker system df
df -h

# Clean up
docker system prune -a
```

2. **Database connection issues:**
```bash
# Test connection
docker exec -it hodos-postgres psql -U hodos -d hodos_production

# Check network
docker network ls
docker network inspect hodos-network
```

3. **SSL certificate issues:**
```bash
# Test SSL
./test-ssl.sh production

# Check certificate
openssl x509 -in nginx/ssl/cert.pem -text -noout

# Nginx config test
docker run --rm -v $(pwd)/nginx:/etc/nginx:ro nginx nginx -t
```

### Performance Issues

1. **Slow API responses:**
- Check Celery worker logs
- Monitor Redis memory usage
- Review PostgreSQL slow query log
- Check for N+1 queries

2. **High memory usage:**
```bash
# Check container stats
docker stats

# Limit container memory
docker update --memory="2g" <container-id>
```

### Getting Help

- Documentation: https://docs.hodos.marketing
- Support: support@hodos.marketing
- GitHub Issues: https://github.com/your-org/hodos-marketing/issues

---

**Last Updated**: August 14, 2025  
**Version**: 2.1.0