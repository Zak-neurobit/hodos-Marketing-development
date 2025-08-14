#!/bin/bash
# HODOS Marketing Platform - SSL Certificate Setup Script

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Functions
print_header() {
    echo -e "\n${GREEN}========================================${NC}"
    echo -e "${GREEN}$1${NC}"
    echo -e "${GREEN}========================================${NC}\n"
}

print_error() {
    echo -e "${RED}ERROR: $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}WARNING: $1${NC}"
}

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_info() {
    echo -e "${BLUE}INFO: $1${NC}"
}

# Check if running as root (needed for certbot)
check_root() {
    if [[ $EUID -ne 0 ]]; then
        print_error "This script must be run as root for SSL certificate generation"
        echo "Please run: sudo $0"
        exit 1
    fi
}

# Create SSL directory
create_ssl_directory() {
    print_header "Creating SSL Directory"
    mkdir -p nginx/ssl
    chmod 755 nginx/ssl
    print_success "SSL directory created at nginx/ssl/"
}

# Option 1: Let's Encrypt with Certbot
setup_letsencrypt() {
    print_header "Let's Encrypt SSL Setup"
    
    # Get domain from user
    read -p "Enter your primary domain (e.g., hodos.ai): " PRIMARY_DOMAIN
    read -p "Include www subdomain? (y/n): " INCLUDE_WWW
    read -p "Include app subdomain? (y/n): " INCLUDE_APP
    read -p "Include api subdomain? (y/n): " INCLUDE_API
    read -p "Enter your email for SSL notifications: " EMAIL
    
    # Build domain list
    DOMAINS="-d $PRIMARY_DOMAIN"
    [[ "$INCLUDE_WWW" == "y" ]] && DOMAINS="$DOMAINS -d www.$PRIMARY_DOMAIN"
    [[ "$INCLUDE_APP" == "y" ]] && DOMAINS="$DOMAINS -d app.$PRIMARY_DOMAIN"
    [[ "$INCLUDE_API" == "y" ]] && DOMAINS="$DOMAINS -d api.$PRIMARY_DOMAIN"
    
    print_info "Domains to be certified: $DOMAINS"
    
    # Check if certbot is installed
    if ! command -v certbot &> /dev/null; then
        print_warning "Certbot not found. Installing..."
        if [[ "$OSTYPE" == "linux-gnu"* ]]; then
            apt-get update
            apt-get install -y certbot
        elif [[ "$OSTYPE" == "darwin"* ]]; then
            brew install certbot
        else
            print_error "Unsupported OS. Please install certbot manually."
            exit 1
        fi
    fi
    
    # Stop nginx if running
    print_info "Stopping nginx to free port 80..."
    docker-compose -f docker-compose.production.yml stop nginx 2>/dev/null || true
    
    # Generate certificate
    print_info "Generating SSL certificate..."
    certbot certonly --standalone --non-interactive --agree-tos --email "$EMAIL" $DOMAINS
    
    if [ $? -eq 0 ]; then
        # Copy certificates
        print_info "Copying certificates to project directory..."
        cp "/etc/letsencrypt/live/$PRIMARY_DOMAIN/fullchain.pem" nginx/ssl/cert.pem
        cp "/etc/letsencrypt/live/$PRIMARY_DOMAIN/privkey.pem" nginx/ssl/key.pem
        
        # Generate DH parameters for extra security
        print_info "Generating DH parameters (this may take a few minutes)..."
        openssl dhparam -out nginx/ssl/dhparam.pem 2048
        
        # Set permissions
        chmod 644 nginx/ssl/cert.pem
        chmod 600 nginx/ssl/key.pem
        chmod 644 nginx/ssl/dhparam.pem
        
        print_success "Let's Encrypt SSL certificate installed successfully!"
        
        # Setup auto-renewal
        setup_auto_renewal "$PRIMARY_DOMAIN"
    else
        print_error "Certificate generation failed"
        exit 1
    fi
}

# Setup auto-renewal for Let's Encrypt
setup_auto_renewal() {
    local DOMAIN=$1
    local SCRIPT_PATH=$(pwd)
    
    print_header "Setting Up Auto-Renewal"
    
    # Create renewal script
    cat > nginx/ssl/renew-cert.sh << EOF
#!/bin/bash
# Auto-renewal script for Let's Encrypt certificates

DOMAIN="$DOMAIN"
PROJECT_PATH="$SCRIPT_PATH"

# Renew certificate
certbot renew --quiet

# Check if renewal was successful
if [ \$? -eq 0 ]; then
    # Copy new certificates
    cp "/etc/letsencrypt/live/\$DOMAIN/fullchain.pem" "\$PROJECT_PATH/nginx/ssl/cert.pem"
    cp "/etc/letsencrypt/live/\$DOMAIN/privkey.pem" "\$PROJECT_PATH/nginx/ssl/key.pem"
    
    # Restart nginx
    cd "\$PROJECT_PATH" && docker-compose -f docker-compose.production.yml restart nginx
fi
EOF
    
    chmod +x nginx/ssl/renew-cert.sh
    
    # Add to crontab
    print_info "Adding cron job for auto-renewal..."
    (crontab -l 2>/dev/null; echo "0 2 * * * $SCRIPT_PATH/nginx/ssl/renew-cert.sh") | crontab -
    
    print_success "Auto-renewal configured to run daily at 2 AM"
}

# Option 2: Self-signed certificate
setup_selfsigned() {
    print_header "Self-Signed Certificate Setup"
    
    print_warning "Self-signed certificates should only be used for development!"
    read -p "Continue? (y/n): " CONTINUE
    
    if [[ "$CONTINUE" != "y" ]]; then
        exit 0
    fi
    
    read -p "Enter domain/hostname (default: localhost): " DOMAIN
    DOMAIN=${DOMAIN:-localhost}
    
    print_info "Generating self-signed certificate for $DOMAIN..."
    
    # Generate private key and certificate
    openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
        -keyout nginx/ssl/key.pem \
        -out nginx/ssl/cert.pem \
        -subj "/C=US/ST=State/L=City/O=HODOS Marketing/CN=$DOMAIN"
    
    # Generate DH parameters
    print_info "Generating DH parameters..."
    openssl dhparam -out nginx/ssl/dhparam.pem 2048
    
    # Set permissions
    chmod 644 nginx/ssl/cert.pem
    chmod 600 nginx/ssl/key.pem
    chmod 644 nginx/ssl/dhparam.pem
    
    print_success "Self-signed certificate created successfully!"
}

# Option 3: Install existing certificate
install_existing() {
    print_header "Install Existing Certificate"
    
    echo "Please ensure you have the following files:"
    echo "  1. Certificate file (usually .crt or .pem)"
    echo "  2. Private key file (usually .key)"
    echo "  3. (Optional) Intermediate/chain certificates"
    echo ""
    
    read -p "Path to certificate file: " CERT_FILE
    read -p "Path to private key file: " KEY_FILE
    read -p "Path to intermediate/chain file (press Enter to skip): " CHAIN_FILE
    
    # Validate files exist
    if [[ ! -f "$CERT_FILE" ]]; then
        print_error "Certificate file not found: $CERT_FILE"
        exit 1
    fi
    
    if [[ ! -f "$KEY_FILE" ]]; then
        print_error "Private key file not found: $KEY_FILE"
        exit 1
    fi
    
    # Copy files
    print_info "Installing certificate files..."
    
    if [[ -n "$CHAIN_FILE" && -f "$CHAIN_FILE" ]]; then
        # Combine certificate and chain
        cat "$CERT_FILE" "$CHAIN_FILE" > nginx/ssl/cert.pem
    else
        cp "$CERT_FILE" nginx/ssl/cert.pem
    fi
    
    cp "$KEY_FILE" nginx/ssl/key.pem
    
    # Generate DH parameters if not exists
    if [[ ! -f "nginx/ssl/dhparam.pem" ]]; then
        print_info "Generating DH parameters..."
        openssl dhparam -out nginx/ssl/dhparam.pem 2048
    fi
    
    # Set permissions
    chmod 644 nginx/ssl/cert.pem
    chmod 600 nginx/ssl/key.pem
    chmod 644 nginx/ssl/dhparam.pem
    
    print_success "Certificate installed successfully!"
}

# Update nginx configuration for SSL
update_nginx_config() {
    print_header "Updating Nginx Configuration"
    
    # Create nginx SSL configuration
    cat > nginx/conf.d/ssl.conf << 'EOF'
# SSL Configuration for HODOS Marketing Platform

server {
    listen 80;
    server_name _;
    
    # Redirect all HTTP traffic to HTTPS
    location / {
        return 301 https://$host$request_uri;
    }
    
    # Allow Let's Encrypt challenges
    location /.well-known/acme-challenge/ {
        root /var/www/certbot;
    }
}

server {
    listen 443 ssl http2;
    server_name _;
    
    # SSL Certificate Configuration
    ssl_certificate /etc/nginx/ssl/cert.pem;
    ssl_certificate_key /etc/nginx/ssl/key.pem;
    ssl_dhparam /etc/nginx/ssl/dhparam.pem;
    
    # SSL Security Configuration
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384:ECDHE-ECDSA-CHACHA20-POLY1305:ECDHE-RSA-CHACHA20-POLY1305:DHE-RSA-AES128-GCM-SHA256:DHE-RSA-AES256-GCM-SHA384;
    ssl_prefer_server_ciphers off;
    ssl_session_timeout 1d;
    ssl_session_cache shared:SSL:50m;
    ssl_session_tickets off;
    ssl_stapling on;
    ssl_stapling_verify on;
    
    # Security Headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Frame-Options "DENY" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;
    add_header Content-Security-Policy "default-src 'self' https:; script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.jsdelivr.net https://unpkg.com; style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; img-src 'self' data: https:; connect-src 'self' https: wss:;" always;
    
    # Frontend
    location / {
        proxy_pass http://frontend;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_cache_bypass $http_upgrade;
        proxy_read_timeout 86400;
    }
    
    # Backend API
    location /api {
        limit_req zone=api_limit burst=20 nodelay;
        
        proxy_pass http://backend;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # CORS headers
        add_header 'Access-Control-Allow-Origin' '$http_origin' always;
        add_header 'Access-Control-Allow-Methods' 'GET, POST, PUT, DELETE, OPTIONS' always;
        add_header 'Access-Control-Allow-Headers' 'DNT,User-Agent,X-Requested-With,If-Modified-Since,Cache-Control,Content-Type,Range,Authorization' always;
        add_header 'Access-Control-Expose-Headers' 'Content-Length,Content-Range' always;
        
        if ($request_method = 'OPTIONS') {
            return 204;
        }
    }
    
    # WebSocket support
    location /ws {
        proxy_pass http://backend;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 86400;
    }
    
    # AI Agents UI
    location /ai {
        proxy_pass http://ai_agents;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_cache_bypass $http_upgrade;
    }
    
    # Flower (Celery monitoring)
    location /flower/ {
        rewrite ^/flower/(.*)$ /$1 break;
        proxy_pass http://flower;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Script-Name /flower;
    }
    
    # Health check endpoint
    location /health {
        access_log off;
        return 200 "healthy\n";
        add_header Content-Type text/plain;
    }
    
    # Static files
    location /static {
        alias /usr/share/nginx/html/static;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }
    
    # API static files
    location /api/static {
        alias /usr/share/nginx/html/api/static;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }
}
EOF
    
    print_success "Nginx SSL configuration created"
}

# Verify SSL setup
verify_ssl() {
    print_header "Verifying SSL Setup"
    
    # Check certificate files
    if [[ -f "nginx/ssl/cert.pem" && -f "nginx/ssl/key.pem" ]]; then
        print_success "Certificate files found"
        
        # Verify certificate
        print_info "Certificate details:"
        openssl x509 -in nginx/ssl/cert.pem -noout -text | grep -E "(Subject:|Issuer:|Not After)"
    else
        print_error "Certificate files not found!"
        return 1
    fi
    
    # Check nginx configuration
    print_info "Testing nginx configuration..."
    docker run --rm -v $(pwd)/nginx:/etc/nginx:ro nginx nginx -t
    
    if [ $? -eq 0 ]; then
        print_success "Nginx configuration is valid"
    else
        print_error "Nginx configuration has errors"
        return 1
    fi
}

# Main menu
main_menu() {
    clear
    echo -e "${GREEN}"
    echo "╔══════════════════════════════════════════════════════╗"
    echo "║         HODOS Marketing SSL Certificate Setup        ║"
    echo "╚══════════════════════════════════════════════════════╝"
    echo -e "${NC}"
    
    echo "Choose SSL certificate option:"
    echo ""
    echo "1) Let's Encrypt (Free SSL) - Recommended for production"
    echo "2) Self-signed certificate - Development only"
    echo "3) Install existing certificate"
    echo "4) Verify current SSL setup"
    echo "5) Exit"
    echo ""
    
    read -p "Select option (1-5): " OPTION
    
    case $OPTION in
        1)
            check_root
            create_ssl_directory
            setup_letsencrypt
            update_nginx_config
            verify_ssl
            ;;
        2)
            create_ssl_directory
            setup_selfsigned
            update_nginx_config
            verify_ssl
            ;;
        3)
            create_ssl_directory
            install_existing
            update_nginx_config
            verify_ssl
            ;;
        4)
            verify_ssl
            ;;
        5)
            echo "Exiting..."
            exit 0
            ;;
        *)
            print_error "Invalid option"
            exit 1
            ;;
    esac
    
    echo ""
    print_success "SSL setup complete!"
    echo ""
    echo "Next steps:"
    echo "1. Update your .env.production file:"
    echo "   APP_DOMAIN=\"your-domain.com\""
    echo "   CORS_ORIGINS=\"https://your-domain.com,https://app.your-domain.com\""
    echo ""
    echo "2. Restart the services:"
    echo "   ./deploy.sh restart"
    echo ""
    echo "3. Access your secure site:"
    echo "   https://your-domain.com"
}

# Run main menu
main_menu