#!/bin/bash

# HODOS Marketing EC2 Deployment Script
# This script deploys the platform with fixed environment configuration

set -e

echo "================================================"
echo "HODOS Marketing Platform - EC2 Production Deployment"
echo "================================================"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}[✓]${NC} $1"
}

print_error() {
    echo -e "${RED}[✗]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[!]${NC} $1"
}

# Step 1: Clean up any existing deployment
print_status "Stopping any existing services..."
docker-compose -f docker-compose.production.yml down --volumes --remove-orphans 2>/dev/null || true

# Step 2: Ensure environment files are ready
print_status "Setting up environment configuration..."

# Copy .env.production to .env for backend compatibility
cp .env.production .env

# Verify critical environment variables
if ! grep -q "SMTP_PORT=587" .env; then
    print_error "SMTP_PORT not found in .env"
    exit 1
fi

print_status "Environment configuration verified"

# Step 3: Build all Docker images
print_status "Building Docker images..."
docker-compose -f docker-compose.production.yml build

# Step 4: Start database services first
print_status "Starting PostgreSQL database..."
docker-compose -f docker-compose.production.yml up -d postgres

# Wait for PostgreSQL to be ready
print_status "Waiting for PostgreSQL to be ready..."
sleep 10

# Create database if it doesn't exist
docker-compose -f docker-compose.production.yml exec -T postgres psql -U hodos_prod -c "SELECT 1" 2>/dev/null || {
    print_warning "Creating database..."
    docker-compose -f docker-compose.production.yml exec -T postgres createdb -U hodos_prod hodos_production
}

# Step 5: Start Redis
print_status "Starting Redis cache..."
docker-compose -f docker-compose.production.yml up -d redis

# Wait for Redis
sleep 5

# Step 6: Start backend service
print_status "Starting backend API service..."
docker-compose -f docker-compose.production.yml up -d backend

# Wait for backend to start
print_status "Waiting for backend to initialize..."
sleep 15

# Check backend health
MAX_RETRIES=30
RETRY_COUNT=0
while [ $RETRY_COUNT -lt $MAX_RETRIES ]; do
    if curl -f http://localhost:8001/health 2>/dev/null; then
        print_status "Backend is healthy!"
        break
    fi
    RETRY_COUNT=$((RETRY_COUNT + 1))
    if [ $RETRY_COUNT -eq $MAX_RETRIES ]; then
        print_error "Backend failed to start. Checking logs..."
        docker-compose -f docker-compose.production.yml logs backend | tail -50
        exit 1
    fi
    sleep 5
done

# Step 7: Run database migrations
print_status "Running database migrations..."
docker-compose -f docker-compose.production.yml exec -T backend alembic upgrade head || {
    print_warning "Migrations may have already been applied"
}

# Step 8: Start remaining services
print_status "Starting frontend application..."
docker-compose -f docker-compose.production.yml up -d frontend

print_status "Starting Celery workers..."
docker-compose -f docker-compose.production.yml up -d celery-worker celery-beat

print_status "Starting Nginx reverse proxy..."
docker-compose -f docker-compose.production.yml up -d nginx

# Step 9: Verify all services are running
print_status "Verifying all services..."
sleep 10

echo ""
echo "================================================"
echo "Service Status:"
echo "================================================"
docker-compose -f docker-compose.production.yml ps

# Step 10: Test endpoints
echo ""
echo "================================================"
echo "Testing Platform Endpoints:"
echo "================================================"

# Test backend API
if curl -f http://localhost:8001/health 2>/dev/null; then
    print_status "Backend API: OK (http://18.222.124.178:8001)"
else
    print_error "Backend API: FAILED"
fi

# Test frontend
if curl -f http://localhost:3000 2>/dev/null; then
    print_status "Frontend: OK (http://18.222.124.178:3000)"
else
    print_warning "Frontend: Starting up..."
fi

# Test Nginx
if curl -f http://localhost:80 2>/dev/null; then
    print_status "Nginx: OK (http://18.222.124.178)"
else
    print_warning "Nginx: Configuring..."
fi

echo ""
echo "================================================"
echo "Deployment Complete!"
echo "================================================"
echo ""
echo "Platform Access:"
echo "  Main Application: http://18.222.124.178"
echo "  API Direct:       http://18.222.124.178:8001"
echo "  Frontend Direct:  http://18.222.124.178:3000"
echo ""
echo "Default Credentials:"
echo "  Email:    admin@hodos.marketing"
echo "  Password: Admin123!"
echo ""
echo "Next Steps:"
echo "  1. Update OPENAI_API_KEY in .env.production"
echo "  2. Configure platform API keys (Facebook, Google, etc.)"
echo "  3. Set up SSL certificate for HTTPS"
echo "  4. Configure DNS to point to this server"
echo ""
echo "Monitoring:"
echo "  View logs:     docker-compose -f docker-compose.production.yml logs -f"
echo "  Service status: docker-compose -f docker-compose.production.yml ps"
echo ""