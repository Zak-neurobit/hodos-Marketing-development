# Docker & Kubernetes Deployment Guide

## Overview

This guide covers deploying the HODOS Marketing Platform using Docker and Kubernetes, including development, staging, and production environments.

## Table of Contents

1. [Docker Deployment](#docker-deployment)
2. [Kubernetes Deployment](#kubernetes-deployment)
3. [Helm Chart Deployment](#helm-chart-deployment)
4. [Environment Configuration](#environment-configuration)
5. [Monitoring & Observability](#monitoring--observability)
6. [Backup & Recovery](#backup--recovery)
7. [Security Best Practices](#security-best-practices)
8. [Troubleshooting](#troubleshooting)

## Docker Deployment

### Prerequisites

- Docker Engine 20.10+
- Docker Compose 2.0+
- 16GB RAM minimum
- 100GB disk space

### Quick Start (Development)

```bash
# Clone the repository
git clone https://github.com/hodos/marketing-platform.git
cd marketing-platform

# Copy environment file
cp .env.example .env

# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Access the application
# Frontend: http://localhost:3000
# API: http://localhost:8000
# Flower: http://localhost:5555
```

### Production Deployment

```bash
# Use production compose file
docker-compose -f docker-compose.production.yml up -d

# Scale services
docker-compose -f docker-compose.production.yml up -d --scale backend=3 --scale celery-worker=5

# Update services with zero downtime
docker-compose -f docker-compose.production.yml up -d --no-deps backend
```

### Docker Commands

```bash
# Build images
docker-compose build

# View running containers
docker-compose ps

# Execute commands in container
docker-compose exec backend python manage.py migrate

# View resource usage
docker stats

# Clean up
docker-compose down -v  # Remove volumes
docker system prune -a  # Clean everything
```

## Kubernetes Deployment

### Prerequisites

- Kubernetes 1.24+
- kubectl configured
- Helm 3.0+
- 3+ worker nodes (production)
- Storage provisioner (EFS, GCE PD, etc.)

### Cluster Setup

#### AWS EKS

```bash
# Create cluster
eksctl create cluster \
  --name hodos-production \
  --region us-east-1 \
  --nodegroup-name workers \
  --node-type t3.large \
  --nodes 3 \
  --nodes-min 3 \
  --nodes-max 10 \
  --managed

# Update kubeconfig
aws eks update-kubeconfig --name hodos-production --region us-east-1
```

#### Google GKE

```bash
# Create cluster
gcloud container clusters create hodos-production \
  --zone us-central1-a \
  --num-nodes 3 \
  --enable-autoscaling \
  --min-nodes 3 \
  --max-nodes 10 \
  --machine-type n2-standard-4 \
  --enable-autorepair \
  --enable-autoupgrade

# Get credentials
gcloud container clusters get-credentials hodos-production --zone us-central1-a
```

### Manual Deployment

```bash
# Create namespace
kubectl create namespace hodos-marketing

# Create secrets
kubectl create secret generic hodos-secrets \
  --from-literal=database-url='postgresql://user:pass@host/db' \
  --from-literal=redis-url='redis://:password@redis:6379' \
  --from-literal=secret-key='your-secret-key' \
  --from-literal=openai-api-key='your-openai-key' \
  -n hodos-marketing

# Apply configurations
kubectl apply -f k8s/base/

# Check deployment status
kubectl get pods -n hodos-marketing
kubectl get services -n hodos-marketing
kubectl get ingress -n hodos-marketing
```

### Using Kustomize

```bash
# Deploy to different environments
kubectl apply -k k8s/overlays/development
kubectl apply -k k8s/overlays/staging
kubectl apply -k k8s/overlays/production

# Preview changes
kubectl kustomize k8s/overlays/production
```

## Helm Chart Deployment

### Installation

```bash
# Add required repositories
helm repo add bitnami https://charts.bitnami.com/bitnami
helm repo add elastic https://helm.elastic.co
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update

# Install with default values
helm install hodos-marketing ./helm/hodos-marketing \
  --namespace hodos-marketing \
  --create-namespace

# Install with custom values
helm install hodos-marketing ./helm/hodos-marketing \
  --namespace hodos-marketing \
  --create-namespace \
  --values ./helm/hodos-marketing/values.production.yaml \
  --set global.domain=yourdomain.com \
  --set backend.secrets.database_url=$DATABASE_URL \
  --set backend.secrets.openai_api_key=$OPENAI_API_KEY
```

### Upgrade

```bash
# Upgrade release
helm upgrade hodos-marketing ./helm/hodos-marketing \
  --namespace hodos-marketing \
  --values ./helm/hodos-marketing/values.production.yaml

# Rollback if needed
helm rollback hodos-marketing 1 --namespace hodos-marketing
```

### Helm Commands

```bash
# List releases
helm list -n hodos-marketing

# Get release status
helm status hodos-marketing -n hodos-marketing

# Get values
helm get values hodos-marketing -n hodos-marketing

# Delete release
helm uninstall hodos-marketing -n hodos-marketing
```

## Environment Configuration

### Required Environment Variables

```bash
# Database
DATABASE_URL=postgresql://user:password@postgres:5432/hodos_marketing
DATABASE_READ_URL=postgresql://user:password@postgres-replica:5432/hodos_marketing

# Redis
REDIS_URL=redis://:password@redis:6379/0
CELERY_BROKER_URL=redis://:password@redis:6379/1

# Security
SECRET_KEY=your-very-secret-key
ALLOWED_HOSTS=api.hodos.ai,app.hodos.ai
CORS_ORIGINS=https://app.hodos.ai

# AI Services
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...

# External Services
STRIPE_API_KEY=sk_live_...
SENDGRID_API_KEY=SG...
AWS_ACCESS_KEY_ID=AKIA...
AWS_SECRET_ACCESS_KEY=...
S3_BUCKET_NAME=hodos-uploads

# OAuth
GOOGLE_CLIENT_ID=...
GOOGLE_CLIENT_SECRET=...
FACEBOOK_APP_ID=...
FACEBOOK_APP_SECRET=...
```

### ConfigMaps and Secrets

```yaml
# configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: hodos-config
  namespace: hodos-marketing
data:
  environment: "production"
  cors-origins: "https://app.hodos.ai"
  s3-bucket-name: "hodos-uploads"
  redis-url: "redis://redis-master:6379"
```

```bash
# Create from file
kubectl create secret generic hodos-secrets \
  --from-env-file=.env.production \
  -n hodos-marketing
```

## Monitoring & Observability

### Prometheus Metrics

```yaml
# ServiceMonitor for backend
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: hodos-backend
  namespace: hodos-marketing
spec:
  selector:
    matchLabels:
      app: hodos-backend
  endpoints:
  - port: metrics
    path: /metrics
    interval: 30s
```

### Grafana Dashboards

Import provided dashboards:
- `grafana/dashboards/hodos-overview.json`
- `grafana/dashboards/hodos-api-metrics.json`
- `grafana/dashboards/hodos-celery.json`

### Logging

```bash
# View logs
kubectl logs -f deployment/hodos-backend -n hodos-marketing

# Stream logs from all pods
kubectl logs -f -l app=hodos-backend -n hodos-marketing --all-containers

# Export logs
kubectl logs deployment/hodos-backend -n hodos-marketing --since=1h > backend-logs.txt
```

### Health Checks

```bash
# Check backend health
curl https://api.hodos.ai/health

# Check all deployments
kubectl get deployments -n hodos-marketing

# Describe problematic pod
kubectl describe pod <pod-name> -n hodos-marketing
```

## Backup & Recovery

### Database Backup

```bash
# Manual backup
kubectl exec -it postgres-primary-0 -n hodos-marketing -- \
  pg_dump -U hodos hodos_marketing | gzip > backup-$(date +%Y%m%d).sql.gz

# Automated backup CronJob
kubectl apply -f k8s/backup/postgres-backup-cronjob.yaml
```

### Volume Snapshots

```yaml
apiVersion: snapshot.storage.k8s.io/v1
kind: VolumeSnapshot
metadata:
  name: postgres-snapshot
  namespace: hodos-marketing
spec:
  volumeSnapshotClassName: csi-snapclass
  source:
    persistentVolumeClaimName: postgres-data-postgres-primary-0
```

### Disaster Recovery

```bash
# Restore database
kubectl exec -i postgres-primary-0 -n hodos-marketing -- \
  psql -U hodos hodos_marketing < backup.sql

# Restore from volume snapshot
kubectl apply -f restore-from-snapshot.yaml
```

## Security Best Practices

### Network Policies

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: backend-network-policy
  namespace: hodos-marketing
spec:
  podSelector:
    matchLabels:
      app: hodos-backend
  policyTypes:
  - Ingress
  - Egress
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: nginx-ingress
    ports:
    - protocol: TCP
      port: 8000
  egress:
  - to:
    - podSelector:
        matchLabels:
          app: postgres
    ports:
    - protocol: TCP
      port: 5432
  - to:
    - podSelector:
        matchLabels:
          app: redis
    ports:
    - protocol: TCP
      port: 6379
```

### Pod Security

```yaml
apiVersion: policy/v1beta1
kind: PodSecurityPolicy
metadata:
  name: hodos-restricted
spec:
  privileged: false
  allowPrivilegeEscalation: false
  requiredDropCapabilities:
    - ALL
  volumes:
    - 'configMap'
    - 'emptyDir'
    - 'projected'
    - 'secret'
    - 'downwardAPI'
    - 'persistentVolumeClaim'
  runAsUser:
    rule: 'MustRunAsNonRoot'
  seLinux:
    rule: 'RunAsAny'
  fsGroup:
    rule: 'RunAsAny'
```

### Secrets Management

```bash
# Use Sealed Secrets
kubectl apply -f https://github.com/bitnami-labs/sealed-secrets/releases/download/v0.18.0/controller.yaml

# Encrypt secret
echo -n mypassword | kubectl create secret generic mysecret \
  --dry-run=client --from-file=password=/dev/stdin -o yaml | \
  kubeseal -o yaml > mysealedsecret.yaml

# Use external secret managers
# - AWS Secrets Manager
# - Google Secret Manager
# - HashiCorp Vault
```

## Troubleshooting

### Common Issues

#### Pods not starting

```bash
# Check pod status
kubectl get pods -n hodos-marketing
kubectl describe pod <pod-name> -n hodos-marketing

# Check events
kubectl get events -n hodos-marketing --sort-by='.lastTimestamp'

# Check resource availability
kubectl top nodes
kubectl describe node <node-name>
```

#### Database connection issues

```bash
# Test connection from pod
kubectl exec -it deployment/hodos-backend -n hodos-marketing -- \
  psql postgresql://user:pass@postgres:5432/db

# Check DNS
kubectl exec -it deployment/hodos-backend -n hodos-marketing -- \
  nslookup postgres-primary
```

#### Ingress not working

```bash
# Check ingress controller
kubectl get pods -n ingress-nginx
kubectl logs -n ingress-nginx deployment/ingress-nginx-controller

# Check certificate
kubectl describe certificate hodos-tls -n hodos-marketing
kubectl describe certificaterequest -n hodos-marketing
```

### Performance Tuning

```bash
# Horizontal Pod Autoscaling
kubectl autoscale deployment hodos-backend \
  --cpu-percent=70 \
  --min=3 --max=10 \
  -n hodos-marketing

# Vertical Pod Autoscaling
kubectl apply -f k8s/vpa/backend-vpa.yaml

# Resource recommendations
kubectl top pods -n hodos-marketing
kubectl describe vpa hodos-backend-vpa -n hodos-marketing
```

### Debug Commands

```bash
# Execute shell in pod
kubectl exec -it deployment/hodos-backend -n hodos-marketing -- /bin/bash

# Port forward for debugging
kubectl port-forward service/hodos-backend 8000:8000 -n hodos-marketing

# Copy files from pod
kubectl cp hodos-marketing/<pod-name>:/app/logs/debug.log ./debug.log

# Run debug pod
kubectl run debug --image=busybox -it --rm --restart=Never -n hodos-marketing -- sh
```

## CI/CD Integration

### GitHub Actions

```yaml
name: Deploy to Kubernetes
on:
  push:
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v3
    
    - name: Build and push Docker image
      env:
        DOCKER_REGISTRY: ${{ secrets.DOCKER_REGISTRY }}
      run: |
        docker build -t $DOCKER_REGISTRY/hodos-backend:$GITHUB_SHA .
        docker push $DOCKER_REGISTRY/hodos-backend:$GITHUB_SHA
    
    - name: Deploy to Kubernetes
      env:
        KUBE_CONFIG: ${{ secrets.KUBE_CONFIG }}
      run: |
        echo "$KUBE_CONFIG" | base64 -d > kubeconfig
        export KUBECONFIG=kubeconfig
        kubectl set image deployment/hodos-backend \
          backend=$DOCKER_REGISTRY/hodos-backend:$GITHUB_SHA \
          -n hodos-marketing
        kubectl rollout status deployment/hodos-backend -n hodos-marketing
```

### GitOps with ArgoCD

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: hodos-marketing
  namespace: argocd
spec:
  project: default
  source:
    repoURL: https://github.com/hodos/marketing-platform
    targetRevision: HEAD
    path: k8s/overlays/production
  destination:
    server: https://kubernetes.default.svc
    namespace: hodos-marketing
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
```

## Production Checklist

- [ ] SSL/TLS certificates configured
- [ ] Resource limits and requests set
- [ ] Horizontal Pod Autoscaling enabled
- [ ] Pod Disruption Budgets configured
- [ ] Network Policies implemented
- [ ] Monitoring and alerting setup
- [ ] Backup strategy implemented
- [ ] Disaster recovery tested
- [ ] Security scanning in CI/CD
- [ ] Load testing completed
- [ ] Documentation updated