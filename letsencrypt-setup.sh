#!/bin/bash
# Let's Encrypt Production Setup Script

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${GREEN}Let's Encrypt SSL Setup for HODOS Marketing${NC}"
echo -e "${GREEN}===========================================${NC}"
echo ""

# Check if running as root
if [[ $EUID -ne 0 ]]; then
   echo "This script must be run as root for Let's Encrypt setup"
   echo "Please run: sudo $0"
   exit 1
fi

# Default values
DOMAIN="hodos.ai"
EMAIL="admin@hodos.ai"

# Get user input
read -p "Enter your primary domain (default: hodos.ai): " USER_DOMAIN
DOMAIN=${USER_DOMAIN:-$DOMAIN}

read -p "Enter your email for SSL notifications: " USER_EMAIL
EMAIL=${USER_EMAIL:-$EMAIL}

echo ""
echo "Setting up SSL for:"
echo "  - $DOMAIN"
echo "  - www.$DOMAIN"
echo "  - app.$DOMAIN"
echo "  - api.$DOMAIN"
echo ""

# Install certbot if not present
if ! command -v certbot &> /dev/null; then
    echo "Installing certbot..."
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        apt-get update
        apt-get install -y certbot
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        brew install certbot
    fi
fi

# Stop nginx to free port 80
echo "Stopping nginx..."
docker-compose -f docker-compose.production.yml stop nginx 2>/dev/null || true

# Generate certificate
echo "Generating Let's Encrypt certificate..."
certbot certonly \
    --standalone \
    --non-interactive \
    --agree-tos \
    --email "$EMAIL" \
    -d "$DOMAIN" \
    -d "www.$DOMAIN" \
    -d "app.$DOMAIN" \
    -d "api.$DOMAIN"

if [ $? -eq 0 ]; then
    # Copy certificates to project
    echo "Installing certificates..."
    cp "/etc/letsencrypt/live/$DOMAIN/fullchain.pem" nginx/ssl/cert.pem
    cp "/etc/letsencrypt/live/$DOMAIN/privkey.pem" nginx/ssl/key.pem
    chmod 644 nginx/ssl/cert.pem
    chmod 600 nginx/ssl/key.pem
    
    echo -e "${GREEN}✓ Let's Encrypt SSL certificate installed successfully!${NC}"
    
    # Setup auto-renewal
    echo "Setting up auto-renewal..."
    (crontab -l 2>/dev/null; echo "0 2 * * * certbot renew --quiet --post-hook 'cd $(pwd) && docker-compose -f docker-compose.production.yml restart nginx'") | crontab -
    
    echo -e "${GREEN}✓ Auto-renewal configured${NC}"
    echo ""
    echo "Next steps:"
    echo "1. Update .env.production:"
    echo "   APP_DOMAIN=\"$DOMAIN\""
    echo "   CORS_ORIGINS=\"https://$DOMAIN,https://www.$DOMAIN,https://app.$DOMAIN,https://api.$DOMAIN\""
    echo ""
    echo "2. Start services with SSL:"
    echo "   ./deploy.sh restart"
else
    echo "Certificate generation failed!"
    echo "Make sure your domain points to this server's IP address."
    exit 1
fi