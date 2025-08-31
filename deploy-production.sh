#!/bin/bash
set -e

# HODOS Marketing Platform - Production Deployment Script
# This script prepares the platform for production deployment

echo "🚀 Starting HODOS Marketing Platform Production Deployment..."

# Check if we're in the right directory
if [ ! -f "backend/main.py" ]; then
    echo "❌ Error: Please run this script from the project root directory"
    exit 1
fi

# Remove mock and test files
echo "🧹 Removing mock and test files..."
rm -f backend/mock_dependencies.py
rm -f backend/test_*.py
rm -f backend/demo_*.py
rm -f backend/fix_*.py
rm -f backend/migrate_*.py
rm -rf backend/tests/
rm -rf backend/__pycache__/
find backend -name "*.pyc" -delete
find backend -name "__pycache__" -type d -exec rm -rf {} +

# Ensure production environment file exists
if [ ! -f "backend/.env" ]; then
    if [ -f "backend/.env.production" ]; then
        echo "📋 Copying production environment template..."
        cp backend/.env.production backend/.env
        echo "⚠️  IMPORTANT: Edit backend/.env with your production values"
    else
        echo "❌ Error: No .env.production template found"
        exit 1
    fi
fi

# Validate required environment variables
echo "🔍 Validating environment configuration..."
source backend/.env

required_vars=(
    "SECRET_KEY"
    "DATABASE_URL" 
    "OPENAI_API_KEY"
    "STRIPE_SECRET_KEY"
)

for var in "${required_vars[@]}"; do
    if [ -z "${!var}" ]; then
        echo "❌ Error: $var is not set in .env file"
        exit 1
    fi
done

# Install production dependencies
echo "📦 Installing production dependencies..."
cd backend
pip install --no-dev -r requirements.txt

# Database migrations
echo "🗄️  Running database migrations..."
if command -v alembic &> /dev/null; then
    alembic upgrade head
else
    echo "⚠️  Alembic not found, skipping migrations"
fi

# Validate Python modules
echo "🐍 Validating Python imports..."
python -c "
try:
    import main
    from core.config_secure import settings
    from agents.autonomous_marketing_system import AutonomousMarketingSystem
    print('✅ All critical modules import successfully')
except Exception as e:
    print(f'❌ Import error: {e}')
    exit(1)
"

# Security check
echo "🔒 Running security checks..."
python -c "
from core.config_secure import settings
if settings.ENVIRONMENT != 'production':
    print('❌ Error: ENVIRONMENT must be set to production')
    exit(1)
if settings.DEBUG:
    print('❌ Error: DEBUG must be False in production')
    exit(1)
if 'sqlite' in settings.DATABASE_URL.lower():
    print('❌ Error: SQLite is not supported in production')
    exit(1)
print('✅ Security checks passed')
"

# Build Docker image if Dockerfile exists
if [ -f "Dockerfile" ]; then
    echo "🐳 Building Docker image..."
    docker build -t hodos-marketing-platform:latest .
fi

cd ..

# Create production docker-compose
echo "📝 Creating production docker-compose..."
cat > docker-compose.production.yml << 'EOF'
version: '3.8'

services:
  backend:
    image: hodos-marketing-platform:latest
    restart: always
    environment:
      - ENVIRONMENT=production
    env_file:
      - backend/.env
    ports:
      - "8000:8000"
    depends_on:
      - database
      - redis
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  frontend:
    build: ./frontend
    restart: always
    ports:
      - "3000:3000"
    environment:
      - NODE_ENV=production
    depends_on:
      - backend

  database:
    image: postgres:15
    restart: always
    environment:
      POSTGRES_DB: hodos_production
      POSTGRES_USER: hodos_user
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./backend/scripts/init-db.sql:/docker-entrypoint-initdb.d/init-db.sql
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U hodos_user -d hodos_production"]
      interval: 10s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    restart: always
    command: redis-server --requirepass ${REDIS_PASSWORD}
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 3

  nginx:
    image: nginx:alpine
    restart: always
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/ssl:/etc/ssl:ro
    depends_on:
      - backend
      - frontend

volumes:
  postgres_data:
  redis_data:
EOF

# Create systemd service file
echo "⚙️  Creating systemd service..."
cat > hodos-marketing.service << 'EOF'
[Unit]
Description=HODOS Marketing Platform
After=docker.service
Requires=docker.service

[Service]
Type=oneshot
RemainAfterExit=true
WorkingDirectory=/opt/hodos-marketing
ExecStart=/usr/bin/docker-compose -f docker-compose.production.yml up -d
ExecStop=/usr/bin/docker-compose -f docker-compose.production.yml down
TimeoutStartSec=0

[Install]
WantedBy=multi-user.target
EOF

# Create monitoring script
echo "📊 Creating monitoring script..."
cat > monitor.sh << 'EOF'
#!/bin/bash
# HODOS Marketing Platform Monitoring Script

echo "🔍 HODOS Marketing Platform Status"
echo "================================="

# Check Docker containers
echo "📦 Docker Containers:"
docker-compose -f docker-compose.production.yml ps

# Check API health
echo -e "\n🏥 API Health Check:"
curl -s http://localhost:8000/health | jq '.' || echo "API not responding"

# Check database
echo -e "\n🗄️  Database Status:"
docker-compose -f docker-compose.production.yml exec database pg_isready -U hodos_user -d hodos_production

# Check logs for errors
echo -e "\n📋 Recent Error Logs:"
docker-compose -f docker-compose.production.yml logs --tail=10 backend | grep -i error || echo "No recent errors"

# Check disk usage
echo -e "\n💾 Disk Usage:"
df -h | grep -E "(Filesystem|/dev/)"

# Check memory usage
echo -e "\n🧠 Memory Usage:"
free -h
EOF

chmod +x monitor.sh

# Final validation
echo "✅ Running final validation..."
python backend/main.py --help > /dev/null 2>&1 && echo "✅ Application starts successfully"

echo ""
echo "🎉 Production deployment preparation complete!"
echo ""
echo "📋 Next Steps:"
echo "1. Edit backend/.env with your production values"
echo "2. Set up SSL certificates in nginx/ssl/"
echo "3. Configure your domain DNS to point to this server"
echo "4. Run: docker-compose -f docker-compose.production.yml up -d"
echo "5. Install systemd service: sudo cp hodos-marketing.service /etc/systemd/system/"
echo "6. Enable service: sudo systemctl enable hodos-marketing"
echo "7. Monitor with: ./monitor.sh"
echo ""
echo "🚨 Security Reminders:"
echo "- Change all default passwords in .env"
echo "- Set up regular backups for database"
echo "- Configure firewall rules"
echo "- Set up SSL/TLS certificates"
echo "- Monitor logs regularly"
echo ""
echo "🚀 Your HODOS Marketing Platform is ready for production!"