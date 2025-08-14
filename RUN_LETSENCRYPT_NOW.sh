#!/bin/bash
# Quick Let's Encrypt Setup for HODOS Marketing

echo "🔐 Let's Encrypt SSL Setup for HODOS Marketing"
echo "=============================================="
echo ""

# Check if Docker is running
if ! docker info &> /dev/null; then
    echo "❌ Docker is not running. Please start Docker Desktop first!"
    exit 1
fi

# Default domain
read -p "Enter your domain (e.g., hodos.ai): " DOMAIN
read -p "Enter your email for SSL notifications: " EMAIL

echo ""
echo "📋 Setting up SSL for:"
echo "  - $DOMAIN"
echo "  - www.$DOMAIN"
echo "  - app.$DOMAIN"
echo "  - api.$DOMAIN"
echo ""

# Stop nginx to free port 80
echo "🛑 Stopping nginx..."
docker-compose -f docker-compose.production.yml stop nginx

echo ""
echo "🔑 Now run this command with sudo:"
echo ""
echo "sudo certbot certonly --standalone \\"
echo "  -d $DOMAIN \\"
echo "  -d www.$DOMAIN \\"
echo "  -d app.$DOMAIN \\"
echo "  -d api.$DOMAIN \\"
echo "  --email $EMAIL \\"
echo "  --non-interactive \\"
echo "  --agree-tos"
echo ""
echo "After certificate generation completes, run:"
echo ""
echo "# Copy certificates"
echo "sudo cp /etc/letsencrypt/live/$DOMAIN/fullchain.pem nginx/ssl/cert.pem"
echo "sudo cp /etc/letsencrypt/live/$DOMAIN/privkey.pem nginx/ssl/key.pem"
echo "sudo chown $USER:$USER nginx/ssl/*.pem"
echo "chmod 644 nginx/ssl/cert.pem"
echo "chmod 600 nginx/ssl/key.pem"
echo ""
echo "# Switch to production SSL config"
echo "mv nginx/conf.d/default.conf nginx/conf.d/default.conf.dev"
echo "cp nginx/conf.d/ssl-production.conf nginx/conf.d/default.conf"
echo ""
echo "# Update domain in nginx config"
echo "sed -i '' 's/hodos.ai/$DOMAIN/g' nginx/conf.d/default.conf"
echo ""
echo "# Update .env.production"
echo "# Add these lines:"
echo "APP_DOMAIN=\"$DOMAIN\""
echo "CORS_ORIGINS=\"https://$DOMAIN,https://www.$DOMAIN,https://app.$DOMAIN,https://api.$DOMAIN\""
echo ""
echo "# Restart services"
echo "./deploy.sh restart"