# HODOS Marketing Platform - Deployment Guide

## 🚀 Overview

This guide covers the complete deployment process for the HODOS Marketing Platform, from local development to production deployment on Kubernetes.

## 📋 Prerequisites

- Docker 20.10+
- Kubernetes 1.28+
- kubectl CLI
- Helm 3.0+
- GitHub account (for container registry)
- Cloud provider account (AWS/GCP/Azure)

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────┐
│              Load Balancer (Nginx)               │
└────────────────┬───────────────┬────────────────┘
                 │               │
          ┌──────▼──────┐ ┌──────▼──────┐
          │   Frontend   │ │   Backend    │
          │  (Next.js)   │ │  (FastAPI)   │
          └─────────────┘ └──────┬───────┘
                                 │
                    ┌────────────┼────────────┐
                    │            │            │
              ┌─────▼────┐ ┌────▼────┐ ┌────▼────┐
              │PostgreSQL │ │  Redis   │ │ Celery  │
              └──────────┘ └──────────┘ └─────────┘
```

## 🐳 Docker Setup

### Building Images

```bash
# Build all images
docker-compose build

# Build specific service
docker-compose build backend

# Build with no cache
docker-compose build --no-cache
```

### Running Locally

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f backend

# Stop services
docker-compose down
```

## ☸️ Kubernetes Deployment

### 1. Namespace Setup

```bash
kubectl create namespace hodos-marketing
kubectl config set-context --current --namespace=hodos-marketing
```

### 2. Secrets Configuration

```bash
# Create secrets from template
cp k8s/base/secrets.yaml k8s/base/secrets.local.yaml
# Edit secrets.local.yaml with your values

# Apply secrets
kubectl apply -f k8s/base/secrets.local.yaml
```

### 3. Deploy Application

```bash
# Deploy to staging
kubectl apply -k k8s/overlays/staging/

# Deploy to production
kubectl apply -k k8s/overlays/production/

# Check deployment status
kubectl get pods
kubectl get services
kubectl get ingress
```

### 4. Database Migrations

```bash
# Run migrations
kubectl exec -it deployment/backend -- alembic upgrade head

# Create initial admin user
kubectl exec -it deployment/backend -- python scripts/create_admin.py
```

## 🔄 CI/CD Pipeline

### GitHub Actions Workflow

The pipeline automatically:

1. **Tests** - Runs unit and integration tests
2. **Security Scan** - Scans for vulnerabilities
3. **Build** - Creates Docker images
4. **Push** - Uploads to GitHub Container Registry
5. **Deploy** - Updates Kubernetes deployments
6. **Verify** - Runs smoke tests

### Manual Deployment

```bash
# Deploy to staging
./scripts/deploy.sh staging

# Deploy to production (requires approval)
./scripts/deploy.sh production
```

## 📊 Monitoring

### Prometheus Metrics

```yaml
# Metrics endpoints
- /metrics          # Application metrics
- /health          # Health check
- /ready           # Readiness check
```

### Grafana Dashboards

Access dashboards at: `https://grafana.hodos.ai`

- **Application Dashboard** - Request rates, latencies, errors
- **Infrastructure Dashboard** - CPU, memory, disk usage
- **Business Metrics** - Campaigns, conversions, revenue

### Alerts

Critical alerts are configured for:
- High error rate (>5%)
- High response time (>1s p95)
- Pod memory usage (>90%)
- Database connections (>80%)

## 🔐 Security

### Container Security

- Non-root containers
- Read-only root filesystem
- Security scanning with Trivy
- Signed images with Cosign

### Network Security

- Network policies for pod communication
- TLS encryption for all traffic
- mTLS between services
- WAF rules on ingress

### Secrets Management

- Kubernetes secrets for sensitive data
- HashiCorp Vault for dynamic secrets
- Encrypted secrets in git (SOPS)
- Regular rotation policy

## 🚦 Deployment Strategies

### Blue-Green Deployment (Production)

```bash
# Deploy to green environment
kubectl apply -k k8s/overlays/production-green/

# Switch traffic
kubectl patch service frontend-service -p '{"spec":{"selector":{"version":"green"}}}'

# Rollback if needed
kubectl patch service frontend-service -p '{"spec":{"selector":{"version":"blue"}}}'
```

### Canary Deployment (Features)

```bash
# Deploy canary version (5% traffic)
kubectl apply -f k8s/canary/backend-canary.yaml

# Increase traffic gradually
kubectl patch virtualservice backend -p '{"spec":{"http":[{"weight":20}]}}'

# Full rollout
kubectl apply -k k8s/overlays/production/
```

## 🔧 Troubleshooting

### Common Issues

#### Pods not starting
```bash
kubectl describe pod <pod-name>
kubectl logs <pod-name> --previous
```

#### Database connection issues
```bash
# Check database pod
kubectl logs deployment/postgres

# Test connection
kubectl exec -it deployment/backend -- python -c "from core.database import engine; print(engine.url)"
```

#### High memory usage
```bash
# Check resource usage
kubectl top pods
kubectl describe node
```

### Rollback Procedure

```bash
# Rollback deployment
kubectl rollout undo deployment/backend

# Check rollout status
kubectl rollout status deployment/backend

# View rollout history
kubectl rollout history deployment/backend
```

## 📈 Scaling

### Horizontal Pod Autoscaling

```yaml
# HPA configuration
spec:
  minReplicas: 3
  maxReplicas: 10
  targetCPUUtilizationPercentage: 70
```

### Manual Scaling

```bash
# Scale backend
kubectl scale deployment backend --replicas=5

# Scale frontend
kubectl scale deployment frontend --replicas=3
```

### Database Scaling

- Read replicas for queries
- Connection pooling with PgBouncer
- Partitioning for large tables

## 🔄 Backup & Recovery

### Database Backups

```bash
# Manual backup
kubectl exec deployment/postgres -- pg_dump -U hodos hodos_db > backup.sql

# Scheduled backups via CronJob
kubectl apply -f k8s/cronjobs/backup.yaml
```

### Disaster Recovery

1. **Database**: Point-in-time recovery from snapshots
2. **Files**: S3 versioning and cross-region replication
3. **Config**: GitOps with version control
4. **Secrets**: Vault backup with encryption

## 📞 Support

- Documentation: https://docs.hodos.ai
- Status Page: https://status.hodos.ai
- Support: support@hodos.ai
- Emergency: +1-555-HODOS-911

---

© 2024 HODOS Marketing. Built with ❤️ for marketers.