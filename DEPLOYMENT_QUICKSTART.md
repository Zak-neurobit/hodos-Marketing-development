# HODOS Marketing Platform - Deployment Instructions

**Last Updated: January 2025**

## Overview
This document provides step-by-step instructions for deploying the HODOS Marketing Platform using Docker Compose.

## Prerequisites
- Docker Engine 20.10+
- Docker Compose 2.0+
- 8GB RAM minimum (16GB recommended)
- 20GB disk space

## Quick Start

1. **Deploy the platform:**
   ```bash
   ./deploy.sh deploy
   ```

   This will:
   - Build all Docker images
   - Start all services
   - Run database migrations
   - Display access URLs

## Manual Deployment Steps

### 1. Environment Setup
The production environment file has been created at `.env.production` with secure credentials.

**Important**: Add your API keys to `.env.production`:
- `OPENAI_API_KEY` - Required for AI features
- Platform API keys (Facebook, Google, etc.)
- `SENDGRID_API_KEY` - For email services
- `STRIPE_SECRET_KEY` - For payment processing
- AWS credentials for S3 storage

### 2. Build Images
```bash
./deploy.sh build
```

### 3. Start Services
```bash
./deploy.sh start
```

### 4. Run Migrations
```bash
./deploy.sh migrate
```

### 5. Create Admin User
```bash
./deploy.sh createsuperuser
```

## Service URLs

Once deployed, access the services at:

- **Frontend**: http://localhost:3002
- **Backend API**: http://localhost:8001
- **API Documentation**: http://localhost:8001/docs
- **AI Agents UI**: http://localhost:7860
- **Flower (Celery Monitor)**: http://localhost:5555
  - Default credentials: admin/changeme

## Management Commands

### View Logs
```bash
# All services
./deploy.sh logs

# Specific service
./deploy.sh logs backend
./deploy.sh logs frontend
```

### Check Status
```bash
./deploy.sh status
```

### Stop Services
```bash
./deploy.sh stop
```

### Restart Services
```bash
./deploy.sh restart
```

### Backup Database
```bash
./deploy.sh backup
```

## Monitoring

### Health Checks
- Backend: http://localhost:8001/health
- Nginx: http://localhost/health

### Metrics
- Prometheus metrics: http://localhost:8001/metrics (when enabled)
- Celery tasks: http://localhost:5555

## Security Notes

1. **Change default passwords**: Update Flower credentials in `.env.production`
2. **SSL/TLS**: Configure SSL certificates in `nginx/ssl/` for production
3. **Firewall**: Only expose ports 80/443 in production
4. **Secrets**: Rotate all API keys and secrets regularly

## Troubleshooting

### Services not starting
```bash
# Check logs
docker-compose -f docker-compose.production.yml logs <service-name>

# Restart specific service
docker-compose -f docker-compose.production.yml restart <service-name>
```

### Database connection issues
```bash
# Check PostgreSQL logs
docker logs hodos-postgres

# Test connection
docker exec -it hodos-postgres psql -U hodos_prod -d hodos_production
```

### Permission issues
```bash
# Fix volume permissions
sudo chown -R $USER:$USER ./
```

## Production Deployment

For production deployment on cloud platforms:

### AWS EC2
1. Use t3.xlarge or larger instance
2. Configure security groups for ports 80/443
3. Use RDS for PostgreSQL
4. Use ElastiCache for Redis
5. Store static files in S3

### Google Cloud
1. Use e2-standard-4 or larger
2. Use Cloud SQL for PostgreSQL
3. Use Memorystore for Redis
4. Use Cloud Storage for static files

### Azure
1. Use Standard_D4s_v3 or larger
2. Use Azure Database for PostgreSQL
3. Use Azure Cache for Redis
4. Use Azure Blob Storage for static files

## Scaling

To scale services:
```bash
# Scale Celery workers
docker-compose -f docker-compose.production.yml up -d --scale celery-worker=4

# For Kubernetes deployment, use the provided Helm charts (coming soon)
```

## Support

For issues or questions:
- Check logs first: `./deploy.sh logs`
- Review documentation in `/backend/docs/`
- Contact support@hodos.ai