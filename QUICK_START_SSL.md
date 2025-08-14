# 🔐 HODOS Marketing - SSL Quick Start Guide

## 🚀 Fastest Way to Get SSL Working

### Option 1: Production Domain with Let's Encrypt (FREE)

```bash
# 1. Run the SSL setup script as root
sudo ./setup-ssl.sh

# 2. Select option 1 (Let's Encrypt)
# 3. Enter your domain details when prompted
# 4. The script will automatically:
#    - Generate SSL certificates
#    - Configure nginx for HTTPS
#    - Set up auto-renewal

# 5. Update your .env.production
APP_DOMAIN="your-domain.com"
CORS_ORIGINS="https://your-domain.com,https://app.your-domain.com"

# 6. Restart services
./deploy.sh restart
```

### Option 2: Local Development (Self-Signed)

```bash
# 1. Run the SSL setup script
./setup-ssl.sh

# 2. Select option 2 (Self-signed)
# 3. Use "localhost" as domain
# 4. Restart services
./deploy.sh restart

# Note: Browser will show security warning - this is normal for self-signed
```

## 📋 Pre-configured SSL Settings

Your platform already includes:
- ✅ Nginx configured for SSL (just needs certificates)
- ✅ Secure SSL protocols (TLS 1.2/1.3 only)
- ✅ Strong cipher suites
- ✅ HSTS headers for security
- ✅ DH parameters generation
- ✅ Auto-renewal setup for Let's Encrypt

## 🔑 Required DNS Setup (for Let's Encrypt)

Before running Let's Encrypt setup, ensure your DNS points to your server:
- `hodos.ai` → Your server IP
- `www.hodos.ai` → Your server IP
- `app.hodos.ai` → Your server IP
- `api.hodos.ai` → Your server IP

## ⚡ Super Quick Commands

```bash
# Check if SSL is working
curl -I https://your-domain.com

# View certificate details
openssl s_client -connect your-domain.com:443 -servername your-domain.com

# Test SSL configuration
./setup-ssl.sh
# Select option 4 (Verify)
```

## 🆘 Troubleshooting

**Port 80 already in use?**
```bash
# Stop any service using port 80
sudo lsof -i :80
sudo kill -9 <PID>
```

**Certificate not working?**
```bash
# Check nginx logs
docker-compose -f docker-compose.production.yml logs nginx

# Verify certificate files exist
ls -la nginx/ssl/
```

**Need to start over?**
```bash
# Remove existing certificates
rm -f nginx/ssl/*.pem

# Run setup again
sudo ./setup-ssl.sh
```

## 🎯 That's It!

Your HODOS Marketing platform will be running with SSL in minutes. The setup script handles all the complex configuration for you.