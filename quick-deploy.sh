#!/bin/bash

# HODOS Marketing - Quick Production Deployment Script
# For rapid deployment to production server

set -e

echo "🚀 HODOS Marketing Platform - Quick Production Deployment"
echo "========================================================="

# Configuration
DOMAIN=${1:-"your-domain.com"}
EMAIL=${2:-"admin@your-domain.com"}

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

# Functions
log() { echo -e "${GREEN}✓${NC} $1"; }
warn() { echo -e "${YELLOW}⚠${NC} $1"; }
error() { echo -e "${RED}✗${NC} $1"; exit 1; }

# Check if running as root
if [[ $EUID -eq 0 ]]; then
   error "This script should not be run as root!"
fi

# Step 1: Environment Setup
log "Setting up environment..."
if [ ! -f .env.production ]; then
    cp .env.production.example .env.production
    warn "Please edit .env.production with your API keys and configuration"
    nano .env.production
fi

# Step 2: Generate secrets if needed
if grep -q "CHANGE_ME" .env.production; then
    log "Generating secure secrets..."
    JWT_SECRET=$(openssl rand -hex 32)
    DB_PASSWORD=$(openssl rand -base64 32)
    REDIS_PASSWORD=$(openssl rand -base64 32)
    
    sed -i "s/JWT_SECRET=.*/JWT_SECRET=$JWT_SECRET/" .env.production
    sed -i "s/DATABASE_PASSWORD=.*/DATABASE_PASSWORD=$DB_PASSWORD/" .env.production
    sed -i "s/REDIS_PASSWORD=.*/REDIS_PASSWORD=$REDIS_PASSWORD/" .env.production
    
    log "Secrets generated and saved"
fi

# Step 3: Update domain
sed -i "s/DOMAIN_NAME=.*/DOMAIN_NAME=$DOMAIN/" .env.production
sed -i "s/ADMIN_EMAIL=.*/ADMIN_EMAIL=$EMAIL/" .env.production

# Step 4: Create required directories
log "Creating required directories..."
sudo mkdir -p /opt/hodos-marketing/{data,logs,backups,uploads,ssl}
sudo chown -R $USER:$USER /opt/hodos-marketing

# Step 5: Pull latest code
log "Pulling latest code from repository..."
git pull origin main

# Step 6: Build Docker images
log "Building Docker images..."
docker-compose -f docker-compose.production.yml build

# Step 7: Start database first
log "Starting database..."
docker-compose -f docker-compose.production.yml up -d postgres redis
sleep 10

# Step 8: Run database migrations
log "Running database migrations..."
docker-compose -f docker-compose.production.yml run --rm backend alembic upgrade head

# Step 9: Start all services
log "Starting all services..."
docker-compose -f docker-compose.production.yml up -d

# Step 10: Wait for services to be ready
log "Waiting for services to be ready..."
for i in {1..30}; do
    if curl -f http://localhost:8000/api/health >/dev/null 2>&1; then
        log "Backend is ready!"
        break
    fi
    echo -n "."
    sleep 2
done

# Step 11: Create admin user
log "Creating admin user..."
docker-compose -f docker-compose.production.yml exec -T backend python -c "
from sqlalchemy.orm import Session
from core.database import SessionLocal, engine
from models.user import User
from core.security import get_password_hash
import sys

db = SessionLocal()
try:
    admin = db.query(User).filter(User.email == '$EMAIL').first()
    if not admin:
        admin = User(
            email='$EMAIL',
            username='admin',
            hashed_password=get_password_hash('ChangeMe123!'),
            is_active=True,
            is_superuser=True
        )
        db.add(admin)
        db.commit()
        print('Admin user created with password: ChangeMe123!')
        print('IMPORTANT: Change this password immediately!')
    else:
        print('Admin user already exists')
except Exception as e:
    print(f'Error: {e}')
    sys.exit(1)
finally:
    db.close()
"

# Step 12: Setup SSL (optional)
if command -v certbot &> /dev/null; then
    log "Setting up SSL certificate..."
    sudo certbot certonly --standalone -d $DOMAIN -d www.$DOMAIN --non-interactive --agree-tos -m $EMAIL || warn "SSL setup failed - configure manually"
else
    warn "Certbot not installed - SSL must be configured manually"
fi

# Step 13: Configure firewall
if command -v ufw &> /dev/null; then
    log "Configuring firewall..."
    sudo ufw allow 22/tcp
    sudo ufw allow 80/tcp
    sudo ufw allow 443/tcp
    sudo ufw --force enable
fi

# Step 14: Setup monitoring
log "Setting up monitoring..."
docker-compose -f docker-compose.production.yml exec -T backend python -c "
import asyncio
from agents.autonomous_monitoring_interface import AutonomousMonitoringInterface

async def setup():
    monitor = AutonomousMonitoringInterface()
    await monitor.initialize()
    print('Monitoring system initialized')

asyncio.run(setup())
" || warn "Monitoring setup failed - configure manually"

# Step 15: Verify deployment
log "Verifying deployment..."
echo ""
echo "🎉 Deployment Status:"
echo "===================="

# Check services
services=("backend" "frontend" "postgres" "redis" "nginx")
for service in "${services[@]}"; do
    if docker-compose -f docker-compose.production.yml ps | grep -q "$service.*Up"; then
        echo "✅ $service: Running"
    else
        echo "❌ $service: Not running"
    fi
done

echo ""
echo "📊 Service URLs:"
echo "==============="
echo "🌐 Frontend: https://$DOMAIN"
echo "🔌 API: https://$DOMAIN/api"
echo "📚 API Docs: https://$DOMAIN/api/docs"
echo "🔄 WebSocket: wss://$DOMAIN/ws"
echo "📈 Monitoring: https://$DOMAIN/grafana (if configured)"
echo ""
echo "👤 Admin Credentials:"
echo "===================="
echo "Email: $EMAIL"
echo "Password: ChangeMe123! (CHANGE IMMEDIATELY!)"
echo ""
echo "📝 Next Steps:"
echo "============="
echo "1. Change admin password immediately"
echo "2. Configure API keys in .env.production"
echo "3. Setup SSL certificate if not done"
echo "4. Configure monitoring alerts"
echo "5. Setup automated backups"
echo "6. Review security settings"
echo ""
echo "🚀 HODOS Marketing Platform is deployed!"
echo "Check the full deployment guide: PRODUCTION_DEPLOYMENT_CHECKLIST.md"